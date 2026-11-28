"""Independent replay of every Croakmancer production book (audit, not game code).

This checker does NOT import the game's math package, the studio mechanics or the Math SDK. It rebuilds the
board from the reel strips (reels/*.csv) and the reveal stop positions, applies every event with its own
model of the rules (design: art brief section 12, design/GDD.md) and fails a book on the first mismatch.

Rules are written here from the design, not read from the implementation:
  scatter pays 8+ anywhere (paytable read from game.yaml symbols), tumbles drop from the strip (SDK padded
  order), Hexbooks (S) and toads (T) never pay; base trigger 4/5/6+ S -> 10/12/15 spins; Hex Hour 3+ S ->
  +5; one Hex Wheel spell per Hex Hour spin; toads multiply a winning spin by sum of plates (+ Royal Hoard
  from stage 1), go to the Hoard on a dead spin; +1 candle per dead spin (max 9); stages at 3/6/9 add 3
  spins, stage 2 doubles the Hoard and grows the board to 6x6, stage 3 to 6x7 with Toad Storm >= 2 toads;
  modes base 1x, bribe 100x (10 spins stage 0), backfire 300x (10 spins stage 1, Hoard 5); win cap 10,000x.
Math 0.4.0 rules (design/GDD.md, written here from the design): the spin after a stage-up casts a guaranteed
  Toad Storm; Hex Hour ends with a Royal Hoard cash-out of hoard x bet (truncated at the cap); Double Hex casts
  two different non-Dud spells in the order fireball, transmute, toadStorm; ante is the base game (Royal
  Sneeze included); decree starts at stage 2 with Hoard 15 (10 spins); toadpocalypse starts at stage 3 with Hoard
  0 (7 spins), opens with a guaranteed Toad Storm, crowns the highest-plate toad of its first Toad Storm (ties:
  lowest reel, then row), holds the Crown Toad on its cell on every later reveal, adds its plate to every
  winning spin and never sends it to the pond; its stage-3 plates exclude 50 and 100.

Usage (repo root):
  .venv/Scripts/python.exe games/croakmancer/math/audit/replay_books.py [--modes base,ante,bribe,backfire,decree,toadpocalypse]
      [--limit N] [--workers 10]
Writes games/croakmancer/math/audit/out/books_<mode>.csv (one feature row per book),
out/replay_<mode>.json (counts, failures, aggregate RNG tallies).
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import time
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import yaml
import zstandard

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[1]
PUBLISH = GAME / "math" / "croakmancer" / "library" / "publish_files"
REELS = GAME / "math" / "croakmancer" / "reels"
EVENTS = GAME / "events"
OUT = HERE / "out"

# ---- design constants (brief 12.1 / 12.3 / 12.4) --------------------------------------------------------
CAP = 1_000_000                      # 10,000x in hundredths of the base bet
LOWS = {"L1", "L2", "L3", "L4", "L5"}
PREMIUMS = {"H1", "H2", "H3", "H4", "H5"}
PAYING = LOWS | PREMIUMS
BASE_TRIGGER = {4: 10, 5: 12}        # 6+ -> 15
RETRIGGER_MIN, RETRIGGER_SPINS = 3, 5
STAGE_AT = {3: 1, 6: 2, 9: 3}
STAGE_SPINS = 3
ROWS = {0: 5, 1: 5, 2: 6, 3: 7}
MIN_TOADS = {0: 1, 1: 1, 2: 1, 3: 2}
MAX_CHARGES = 9
PLATES = {2, 3, 5, 10, 25, 50, 100}
MODE_START = {"base": None, "ante": None, "bribe": (10, 0, 0, 0), "backfire": (10, 1, 3, 5),
              "decree": (10, 2, 6, 15), "toadpocalypse": (7, 3, 9, 0)}  # spins, stage, charges, hoard
# published prices: game.yaml bet_modes (the replay checks books, not prices; compliance checks index.json)
MODE_COST = {m: float(v["cost"]) for m, v in
             yaml.safe_load((GAME / "game.yaml").read_text(encoding="utf-8"))["math"]["bet_modes"].items()}
SNEEZE_MODES = {"base", "ante"}
FB_MODES = {"backfire"}                 # Royal Backfire strips FB5-FB7; every other Hex Hour uses FR5-FR7
CROWN_MODES = {"toadpocalypse"}
OPENING_TOAD_MODES = {"toadpocalypse"}
CROWN_STAGE = 3
SPELL_ORDER = ("fireball", "transmute", "toadStorm")
DOUBLE_HEX_PAIRS = {("fireball", "toadStorm"), ("transmute", "toadStorm"), ("fireball", "transmute")}
# natural-book plates by mode at stage 3 (other stages: PLATES); max-win books use their own search wheel
STAGE3_PLATES = {"toadpocalypse": {2, 3, 5, 10, 25}}
WCAP_PLATES = {10, 25, 50, 100}
STAGE_NAMES = {1: "backfire", 2: "toadquake", 3: "toadpocalypse"}


class Fail(Exception):
    pass


def load_paytable() -> dict[str, dict[int, int]]:
    """count -> pay in hundredths, from game.yaml symbols (the published paytable)."""
    spec = yaml.safe_load((GAME / "game.yaml").read_text(encoding="utf-8"))
    table = {}
    for sym in spec["symbols"]:
        if "pays" not in sym:
            continue
        per = {}
        for rng, pay in sym["pays"].items():
            lo, hi = (int(x) for x in str(rng).split("-"))
            cents = round(float(pay) * 100)
            assert abs(cents - float(pay) * 100) < 1e-6, (sym["id"], pay)
            for n in range(lo, hi + 1):
                per[n] = cents
        table[sym["id"]] = per
    return table


def load_reels() -> dict[str, list[list[str]]]:
    sets = {}
    for f in REELS.glob("*.csv"):
        rows = [r for r in csv.reader(f.read_text(encoding="utf-8").splitlines()) if r]
        sets[f.stem] = [[row[c] for row in rows] for c in range(len(rows[0]))]
    return sets


def load_schemas() -> dict[str, dict]:
    return {p.name.split(".")[0]: json.loads(p.read_text(encoding="utf-8")) for p in EVENTS.glob("*.schema.json")}


def schema_errors(value, schema, path="$") -> list[str]:
    """Minimal JSON-schema subset used by events/*.schema.json (type, const, enum, min/max, required,
    properties, additionalProperties false, items, minItems/maxItems, oneOf)."""
    errs = []
    if "oneOf" in schema:
        ok = sum(1 for s in schema["oneOf"] if not schema_errors(value, s, path))
        if ok != 1:
            errs.append(f"{path}: matches {ok} oneOf branches")
        return errs
    t = schema.get("type")
    tmap = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}
    if t == "integer":
        if not (isinstance(value, int) and not isinstance(value, bool)):
            return [f"{path}: not integer"]
    elif t and not isinstance(value, tmap[t]):
        return [f"{path}: not {t}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: != const {schema['const']}")
    if "enum" in schema and not any(value == e and type(value) is type(e) for e in schema["enum"]):
        errs.append(f"{path}: {value!r} not in enum")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: {value} < {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path}: {value} > {schema['maximum']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: missing {k}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for k in value:
                if k not in props:
                    errs.append(f"{path}: extra key {k}")
        for k, s in props.items():
            if k in value:
                errs += schema_errors(value[k], s, f"{path}.{k}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, v in enumerate(value):
                errs += schema_errors(v, schema["items"], f"{path}[{i}]")
    return errs


# SDK events: exact key sets (the contract the shared frontend handlers read).
SDK_KEYS = {
    "reveal": {"index", "type", "board", "paddingPositions", "gameType", "anticipation"},
    "winInfo": {"index", "type", "totalWin", "wins"},
    "updateTumbleWin": {"index", "type", "amount"},
    "tumbleBoard": {"index", "type", "newSymbols", "explodingSymbols"},
    "setWin": {"index", "type", "amount", "winLevel"},
    "setTotalWin": {"index", "type", "amount"},
    "freeSpinTrigger": {"index", "type", "totalFs", "positions"},
    "freeSpinRetrigger": {"index", "type", "totalFs", "positions"},
    "updateFreeSpin": {"index", "type", "amount", "total"},
    "freeSpinEnd": {"index", "type", "amount", "winLevel"},
    "finalWin": {"index", "type", "amount"},
    "wincap": {"index", "type", "amount"},
}

G: dict = {}


def init_worker():
    G["pay"] = load_paytable()
    G["reels"] = load_reels()
    G["schemas"] = load_schemas()


class Replay:
    def __init__(self, book: dict, mode: str):
        self.b = book
        self.mode = mode
        self.ev = book["events"]
        self.i = 0
        self.crit = book.get("criteria", "")
        self.wc_book = self.crit == "wincap"
        self.total = 0           # cents, uncapped running round win
        self.base_win = 0
        self.free_win = 0
        self.wincap = False
        self.sneeze = ""
        self.f = Counter()       # per-book features
        self.agg = Counter()     # RNG tallies
        self.crown = None        # (reel, row) of the Crown Toad at the end of the last spin
        self.crown_plate = 0
        self.pending_ts = False  # a guaranteed Toad Storm is due on the next spin

    # ---- cursor -------------------------------------------------------------------------------------------
    def peek(self):
        return self.ev[self.i]["type"] if self.i < len(self.ev) else None

    def take(self, typ):
        if self.i >= len(self.ev):
            raise Fail(f"expected {typ}, book ended")
        e = self.ev[self.i]
        if e["type"] != typ:
            raise Fail(f"event {self.i}: expected {typ}, got {e['type']}")
        if e.get("index") != self.i:
            raise Fail(f"event {self.i}: index field {e.get('index')}")
        if typ in SDK_KEYS:
            if set(e) != SDK_KEYS[typ]:
                raise Fail(f"event {self.i} {typ}: keys {sorted(e)}")
        else:
            errs = schema_errors(e, G["schemas"][typ])
            if errs:
                raise Fail(f"event {self.i} {typ} schema: {errs[:3]}")
        self.i += 1
        return e

    # ---- board ----------------------------------------------------------------------------------------------
    def reveal(self, gametype: str, rows: int, allowed_sets: list[str]):
        e = self.take("reveal")
        if e["gameType"] != gametype:
            raise Fail(f"reveal {e['index']} gameType {e['gameType']} != {gametype}")
        board = [[c["name"] for c in col] for col in e["board"]]
        if len(board) != 6 or any(len(col) != rows + 2 for col in board):
            raise Fail(f"reveal {e['index']}: board shape {[len(c) for c in board]} != 6x{rows}+2 padding")
        for col in e["board"]:
            for c in col:
                if c["name"] == "S" and c.get("scatter") is not True:
                    raise Fail("reveal: S without scatter flag")
        pos = list(e["paddingPositions"])
        match = None
        for name in allowed_sets:
            strips = G["reels"][name]
            if all(board[r][k] == strips[r][(pos[r] - 1 + k) % len(strips[r])] for r in range(6) for k in range(rows + 2)):
                match = name
                break
        if match is None:
            raise Fail(f"reveal {e['index']}: board does not match strips {allowed_sets} at stops {pos}")
        self.strips = G["reels"][match]
        self.set_name = match
        self.pos = pos
        self.rows = rows
        self.top = [board[r][0] for r in range(6)]
        self.board = [board[r][1:rows + 1] for r in range(6)]
        self.plate = [[0] * rows for _ in range(6)]
        self.crowned_cell = [[False] * rows for _ in range(6)]
        if "T" in {s for col in self.board for s in col}:
            raise Fail("toad on a reel strip")
        self.f[f"set_{match}"] += 1
        return e

    def cells(self, pred):
        return [(r, k) for r in range(6) for k in range(self.rows) if pred(self.board[r][k])]

    def s_count(self):
        return len(self.cells(lambda s: s == "S"))

    def tumble(self, e, exploding: set):
        got = {(p["reel"], p["row"] - 1) for p in e["explodingSymbols"]}
        if len(got) != len(e["explodingSymbols"]) or got != exploding:
            raise Fail(f"tumbleBoard {e['index']}: exploding {sorted(got)} != expected {sorted(exploding)}")
        for r, k in got:
            if self.board[r][k] in ("S", "T"):
                raise Fail(f"tumbleBoard {e['index']}: {self.board[r][k]} removed")
        for r in range(6):
            n = sum(1 for (rr, _) in got if rr == r)
            new = [c["name"] for c in e["newSymbols"][r]]
            if len(new) != n:
                raise Fail(f"tumbleBoard {e['index']}: reel {r} {len(new)} new symbols for {n} removed")
            if n == 0:
                continue
            strip, L, p = self.strips[r], len(self.strips[r]), self.pos[r]
            expect = [strip[(p - n - 1 + j) % L] for j in range(n)]   # [new padding, then symbols top-down]
            if new != expect:
                raise Fail(f"tumbleBoard {e['index']}: reel {r} new {new} != strip {self.set_name} {expect}")
            keep = [(self.board[r][k], self.plate[r][k], self.crowned_cell[r][k]) for k in range(self.rows) if (r, k) not in got]
            col = [(s, 0, False) for s in new[1:]] + [(self.top[r], 0, False)] + keep
            self.board[r] = [s for s, _, _ in col]
            self.plate[r] = [pl for _, pl, _ in col]
            self.crowned_cell[r] = [c for _, _, c in col]
            self.top[r] = new[0]
            self.pos[r] = p - n

    def wins(self):
        counts = defaultdict(list)
        for r in range(6):
            for k in range(self.rows):
                counts[self.board[r][k]].append((r, k))
        out = {}
        for sym, cells in counts.items():
            if sym in PAYING and len(cells) >= 8:
                out[sym] = (cells, G["pay"][sym][len(cells)])
        return out

    # ---- spin phases ---------------------------------------------------------------------------------------
    def spell(self, source: str, gametype: str, stage: int):
        """One Hex Wheel / Royal Sneeze cast; a Double Hex is two spellCast events (combo, comboIndex 0 and 1)."""
        e = self.ev[self.i] if self.i < len(self.ev) else {}
        if not e.get("combo"):
            return self.one_spell(source, gametype, stage, None)
        if gametype != "freegame":
            raise Fail("Double Hex outside Hex Hour")
        first = self.one_spell(source, gametype, stage, 0)
        second = self.one_spell(source, gametype, stage, 1)
        if (first, second) not in DOUBLE_HEX_PAIRS:
            raise Fail(f"Double Hex pair {first}+{second} (order fireball, transmute, toadStorm; no Dud)")
        self.f["double_hex"] += 1
        self.agg[f"double_hex|{self.mode}|{'wc' if self.wc_book else 'nat'}|stage{stage}|{first}+{second}"] += 1
        return f"{first}+{second}"

    def one_spell(self, source: str, gametype: str, stage: int, combo_index):
        e = self.take("spellCast")
        if e["source"] != source or e["gameType"] != gametype:
            raise Fail(f"spellCast {e['index']}: source/gameType {e['source']}/{e['gameType']}")
        if e["combo"] != (combo_index is not None) or e["comboIndex"] != combo_index:
            raise Fail(f"spellCast {e['index']}: combo {e['combo']}/{e['comboIndex']} expected {combo_index}")
        spell = e["spell"]
        if e["guaranteed"]:
            if spell != "toadStorm" or not self.pending_ts:
                raise Fail(f"spellCast {e['index']}: guaranteed {spell} without a stage-up or opening")
            self.pending_ts = False
            self.f["guaranteed_ts"] += 1
        elif self.pending_ts and gametype == "freegame":
            raise Fail(f"spellCast {e['index']}: {spell} where a guaranteed Toad Storm is due")
        if not e["guaranteed"] and source == "hexWheel":  # Hex Wheel draws only (no Royal Sneeze)
            self.agg[f"wheel|{self.mode}|{'wc' if self.wc_book else 'nat'}|stage{stage}|"
                     f"{'combo' if combo_index is not None else 'single'}|{spell}"] += 1
        self.agg[f"spell|{source}|{'wc' if self.wc_book else 'nat'}|{spell}"] += 1
        got = {(p["reel"], p["row"] - 1): p["from"] for p in e["positions"]}
        if spell == "fireball":
            lows = {c: self.board[c[0]][c[1]] for c in self.cells(lambda s: s in LOWS)}
            if got != lows or e["transmute"] is not None:
                raise Fail(f"fireball {e['index']}: burned {len(got)} cells != {len(lows)} lows on board")
            if lows:
                self.tumble(self.take("tumbleBoard"), set(lows))
            else:
                self.f["fireball_no_lows"] += 1
        elif spell == "transmute":
            t = e["transmute"]
            present = {self.board[r][k] for r, k in self.cells(lambda s: s in LOWS)}
            if t is None or t["to"] not in PREMIUMS or t["from"] not in LOWS:
                raise Fail(f"transmute {e['index']}: {t}")
            if present and t["from"] not in present:
                raise Fail(f"transmute {e['index']}: {t['from']} not on board {sorted(present)}")
            cells = {c: t["from"] for c in self.cells(lambda s: s == t["from"])}
            if got != cells:
                raise Fail(f"transmute {e['index']}: positions != every {t['from']} cell")
            for r, k in cells:
                self.board[r][k] = t["to"]
            self.agg[f"transmute_to|{source}|{'wc' if self.wc_book else 'nat'}|{t['to']}"] += 1
        elif spell in ("toadStorm", "dud"):
            if got or e["transmute"] is not None:
                raise Fail(f"{spell} {e['index']}: positions/transmute not empty")
            if spell == "toadStorm":
                if gametype != "freegame":
                    raise Fail("toad storm outside Hex Hour")
                d = self.take("toadDrop")
                mn = MIN_TOADS[stage]
                if d["minimum"] != mn or not (mn <= len(d["toads"]) <= 4):
                    raise Fail(f"toadDrop {d['index']}: {len(d['toads'])} toads, minimum {d['minimum']} at stage {stage}")
                seen = set()
                for t in d["toads"]:
                    r, k = t["reel"], t["row"] - 1
                    if (r, k) in seen or not (0 <= k < self.rows):
                        raise Fail(f"toadDrop {d['index']}: bad cell {(r, k)}")
                    seen.add((r, k))
                    if self.board[r][k] != t["from"] or t["from"] not in PAYING:
                        raise Fail(f"toadDrop {d['index']}: from {t['from']} but board has {self.board[r][k]}")
                    allowed = WCAP_PLATES if self.wc_book else (STAGE3_PLATES.get(self.mode, PLATES) if stage == 3 else PLATES)
                    if t["plate"] not in allowed:
                        raise Fail(f"toadDrop {d['index']}: plate {t['plate']} not in {sorted(allowed)} ({self.mode} stage {stage})")
                    self.board[r][k], self.plate[r][k] = "T", t["plate"]
                    self.agg[f"plate|{'wc' if self.wc_book else 'nat'}|{t['plate']}"] += 1
                    self.agg[f"plate_by|{self.mode}|{'wc' if self.wc_book else 'nat'}|stage{stage}|{t['plate']}"] += 1
                self.agg[f"toads|{'wc' if self.wc_book else 'nat'}|min{mn}|{len(d['toads'])}"] += 1
                if self.mode in CROWN_MODES and stage >= CROWN_STAGE and self.crown is None:
                    c = self.take("crownToad")
                    best = max(t["plate"] for t in d["toads"])
                    cell = min((t["reel"], t["row"] - 1) for t in d["toads"] if t["plate"] == best)
                    if c["phase"] != "crowned" or (c["position"]["reel"], c["position"]["row"] - 1) != cell \
                            or c["plate"] != best or c["covered"] is not None:
                        raise Fail(f"crownToad {c['index']}: {c} != crowned {cell} plate {best}")
                    self.crown, self.crown_plate = cell, best
                    self.crowned_cell[cell[0]][cell[1]] = True
                    self.f["crown_plate"] = best
                    self.agg[f"crown_plate|{'wc' if self.wc_book else 'nat'}|{best}"] += 1
        else:
            raise Fail(f"unknown spell {spell}")
        if source == "royalSneeze":
            if spell not in ("fireball", "transmute") or self.mode not in SNEEZE_MODES or gametype != "basegame":
                raise Fail(f"royal sneeze {spell} in mode {self.mode}/{gametype}")
        return spell

    def resolve(self):
        """Win evaluation and tumbles; returns spin win (cents, before toads)."""
        spin = 0
        while True:
            w = self.wins()
            if not w:
                return spin
            e = self.take("winInfo")
            got = {}
            for win in e["wins"]:
                cells = {(p["reel"], p["row"] - 1) for p in win["positions"]}
                if len(cells) != len(win["positions"]):
                    raise Fail(f"winInfo {e['index']}: duplicate positions")
                m = win["meta"]
                if win["symbol"] in got or m["globalMult"] != 1 or m["clusterMult"] != 1 or m["winWithoutMult"] != win["win"]:
                    raise Fail(f"winInfo {e['index']}: meta {m}")
                got[win["symbol"]] = (cells, win["win"])
            exp = {s: (set(c), p) for s, (c, p) in w.items()}
            if got != exp:
                raise Fail(f"winInfo {e['index']}: wins {[(s, len(c), p) for s, (c, p) in got.items()]} != "
                           f"{[(s, len(c), p) for s, (c, p) in exp.items()]}")
            tw = sum(p for _, p in exp.values())
            if e["totalWin"] != tw:
                raise Fail(f"winInfo {e['index']}: totalWin {e['totalWin']} != {tw}")
            for s, (c, p) in exp.items():
                self.agg[f"pay|{s}|{len(c)}"] += 1
            spin += tw
            u = self.take("updateTumbleWin")
            if u["amount"] != min(spin, CAP):
                raise Fail(f"updateTumbleWin {u['index']}: {u['amount']} != {spin}")
            if self.total + spin >= CAP:
                self.cap_event(self.total + spin)
                return spin
            self.tumble(self.take("tumbleBoard"), {c for cells, _ in exp.values() for c in cells})
            self.f["tumbles"] += 1

    def cap_event(self, running):
        e = self.take("wincap")
        if e["amount"] != CAP or running < CAP:
            raise Fail(f"wincap {e['index']}: amount {e['amount']} running {running}")
        self.wincap = True

    def toads(self, crown=True):
        return [(r, k, self.plate[r][k]) for r in range(6) for k in range(self.rows)
                if self.board[r][k] == "T" and (crown or not self.crowned_cell[r][k])]

    def crown_cell(self):
        cells = [(r, k) for r in range(6) for k in range(self.rows) if self.crowned_cell[r][k]]
        if len(cells) > 1 or (self.crown is not None and not cells):
            raise Fail(f"Crown Toad cells {cells}")
        return cells[0] if cells else None

    def end_spin(self, spin):
        if spin > 0 and not self.wincap:
            e = self.take("setWin")
            if e["amount"] != min(spin, CAP):
                raise Fail(f"setWin {e['index']}: {e['amount']} != {spin}")
        e = self.take("setTotalWin")
        if e["amount"] != min(self.total, CAP):
            raise Fail(f"setTotalWin {e['index']}: {e['amount']} != {min(self.total, CAP)}")

    # ---- round ---------------------------------------------------------------------------------------------
    def run(self):
        b = self.b
        if self.mode in ("base", "ante") and not self.wc_book and self.crit not in ("0", "basegame", "freegame"):
            raise Fail(f"criteria {self.crit}")
        # base spin
        self.reveal("basegame", 5, ["BR0"])
        s0 = self.s_count()
        self.f["reveal_S"] = s0
        if MODE_START[self.mode] is not None and s0 != 4:
            raise Fail(f"bought entry reveal shows {s0} Hexbooks, expected exactly 4")
        sneeze = ""
        if self.peek() == "spellCast":
            sneeze = self.spell("royalSneeze", "basegame", 0)
        self.sneeze = sneeze
        spin = self.resolve()
        if self.wincap:
            raise Fail("wincap in the base spin")  # not expected; handled as failure to look at it
        self.total += spin
        self.base_win = spin
        self.end_spin(spin)
        s_final = self.s_count()
        self.f["base_S"] = s_final
        if MODE_START[self.mode] is None:
            if s_final >= 4:
                exp_fs = BASE_TRIGGER.get(s_final, 15)
                self.hex_hour(exp_fs, 0, 0, 0)
            elif self.peek() == "freeSpinTrigger":
                raise Fail(f"trigger with {s_final} Hexbooks")
        else:
            spins, stage, charges, hoard = MODE_START[self.mode]
            self.hex_hour(spins, stage, charges, hoard)
        e = self.take("finalWin")
        pm = b["payoutMultiplier"]
        if e["amount"] != pm or pm != min(self.total, CAP):
            raise Fail(f"finalWin {e['amount']} payoutMultiplier {pm} replayed {min(self.total, CAP)}")
        if self.i != len(self.ev):
            raise Fail(f"{len(self.ev) - self.i} events after finalWin")
        if self.wincap != (pm == CAP and self.total >= CAP):
            raise Fail("wincap flag vs payout")
        if self.wc_book and pm != CAP:
            raise Fail("wincap criteria book below the cap")
        if round(b.get("baseGameWins", 0) * 100) != min(self.base_win, CAP) or \
                round(b.get("freeGameWins", 0) * 100) != min(self.free_win, CAP):
            raise Fail(f"baseGameWins/freeGameWins {b.get('baseGameWins')}/{b.get('freeGameWins')} vs "
                       f"{self.base_win}/{self.free_win}")

    def hex_hour(self, tot, stage, charges, hoard):
        e = self.take("freeSpinTrigger")
        scat = {(p["reel"], p["row"] - 1) for p in e["positions"]}
        if e["totalFs"] != tot or scat != set(self.cells(lambda s: s == "S")):
            raise Fail(f"freeSpinTrigger: totalFs {e['totalFs']} != {tot} or positions != Hexbooks")
        h = self.take("hexHourStart")
        exp = {"stage": stage, "charges": charges, "hoard": hoard, "hoardActive": stage >= 1, "rows": ROWS[stage],
               "minToads": MIN_TOADS[stage], "totalFs": tot, "hoardCashOut": True,
               "crownToad": self.mode in CROWN_MODES, "openingToadStorm": self.mode in OPENING_TOAD_MODES}
        self.pending_ts = self.mode in OPENING_TOAD_MODES
        if any(h[k] != v for k, v in exp.items()):
            raise Fail(f"hexHourStart {h} != {exp}")
        self.f.update(bonus=1, start_fs=tot, start_stage=stage)
        played = 0
        fset = "FB" if self.mode in FB_MODES else "FR"
        max_hoard = hoard
        while played < tot and not self.wincap:
            u = self.take("updateFreeSpin")
            if u["amount"] != played or u["total"] != tot:
                raise Fail(f"updateFreeSpin {u['index']}: {u['amount']}/{u['total']} != {played}/{tot}")
            played += 1
            rows = ROWS[stage]
            self.reveal("freegame", rows, ["WCAP"] if self.wc_book else [f"{fset}{rows}"])
            self.f[f"spins_rows{rows}"] += 1
            if self.crown is not None:
                c = self.take("crownToad")
                r0, k0 = self.crown
                if c["phase"] != "held" or (c["position"]["reel"], c["position"]["row"] - 1) != self.crown \
                        or c["plate"] != self.crown_plate or c["covered"] != self.board[r0][k0]:
                    raise Fail(f"crownToad {c['index']}: {c} != held at {self.crown} plate {self.crown_plate} "
                               f"covering {self.board[r0][k0]}")
                self.board[r0][k0], self.plate[r0][k0], self.crowned_cell[r0][k0] = "T", self.crown_plate, True
                self.f["crown_held"] += 1
            elif self.peek() == "crownToad":
                raise Fail("crownToad held without a Crown Toad")
            spell = self.spell("hexWheel", "freegame", stage)
            spin = self.resolve()
            toads = self.toads()
            dead = spin == 0
            crown_now = self.crown_cell()
            if dead and toads and not self.wincap and not self.toads(crown=False):
                toads = []   # only the Crown Toad: it stays and never feeds the pond
            if toads and not self.wincap:
                pond = self.toads(crown=False) if dead else toads
                plates = sum(p for *_, p in pond)
                tl = [{"reel": r, "row": k + 1, "plate": p} for r, k, p in pond]
                if dead:
                    t = self.take("toadToPond")
                    hoard += plates
                    if sorted(map(json.dumps, t["toads"])) != sorted(map(json.dumps, tl)) or t["added"] != plates \
                            or t["hoard"] != hoard:
                        raise Fail(f"toadToPond {t['index']}: {t} vs toads {tl} hoard {hoard}")
                    self.f["pond_plates"] += plates
                else:
                    t = self.take("toadMultiply")
                    hv = hoard if stage >= 1 else 0
                    mult = plates + hv
                    win = spin * mult
                    if sorted(map(json.dumps, t["toads"])) != sorted(map(json.dumps, tl)) or t["plates"] != plates \
                            or t["hoard"] != hv or t["multiplier"] != mult or t["baseWin"] != spin or t["win"] != win:
                        raise Fail(f"toadMultiply {t['index']}: {t} vs plates {plates} hoard {hv} base {spin}")
                    exp_crown = None if crown_now is None else {"reel": crown_now[0], "row": crown_now[1] + 1,
                                                                 "plate": self.crown_plate}
                    if t["crown"] != exp_crown:
                        raise Fail(f"toadMultiply {t['index']}: crown {t['crown']} != {exp_crown}")
                    if crown_now is not None:
                        self.f["crown_mults"] += 1
                        self.f["crown_extra"] += spin * self.crown_plate
                    self.f["toad_extra"] += win - spin
                    self.f["hoard_extra"] += spin * hv
                    self.f["toad_mults"] += 1
                    self.f["max_mult"] = max(self.f["max_mult"], mult)
                    if win > CAP:
                        self.f["toad_win_over_cap"] = 1
                    spin = win
                    if self.total + spin >= CAP:
                        self.cap_event(self.total + spin)
            elif toads and self.wincap:
                self.f["toads_unused_at_cap"] += 1
            elif self.crown is not None and spin > 0 and not self.wincap:
                raise Fail("winning spin with a Crown Toad but no toadMultiply")
            if self.peek() in ("toadToPond", "toadMultiply"):
                raise Fail("toad event without toads or after the cap")
            self.total += spin
            self.free_win += spin
            self.end_spin(spin)
            self.f["dead_spins"] += dead
            if self.crown is not None:
                self.crown = self.crown_cell()
            if self.wincap:
                break
            if dead and charges < MAX_CHARGES:
                m = self.take("meterCharge")
                charges += 1
                nxt = min([t for t in STAGE_AT if t > charges], default=None)
                if m["charges"] != charges or m["nextStageAt"] != nxt:
                    raise Fail(f"meterCharge {m['index']}: {m} != {charges}/{nxt}")
                if charges in STAGE_AT and STAGE_AT[charges] > stage:
                    s = self.take("stageUp")
                    stage = STAGE_AT[charges]
                    tot += STAGE_SPINS
                    doubled = stage == 2
                    if doubled:
                        hoard *= 2
                    exp = {"stage": stage, "name": STAGE_NAMES[stage], "extraSpins": STAGE_SPINS, "totalFs": tot,
                           "rows": ROWS[stage], "hoard": hoard, "hoardDoubled": doubled, "hoardActive": True,
                           "minToads": MIN_TOADS[stage]}
                    if any(s[k] != v for k, v in exp.items()):
                        raise Fail(f"stageUp {s} != {exp}")
                    self.f[f"reach{stage}"] = 1
                    self.pending_ts = True   # the next spin casts a guaranteed Toad Storm
            elif self.peek() == "meterCharge":
                raise Fail("meterCharge on a winning spin or a full meter")
            if self.peek() == "stageUp":
                raise Fail("unexpected stageUp")
            sc = self.s_count()
            if sc >= RETRIGGER_MIN:
                r = self.take("freeSpinRetrigger")
                tot += RETRIGGER_SPINS
                scat = {(p["reel"], p["row"] - 1) for p in r["positions"]}
                if r["totalFs"] != tot or scat != set(self.cells(lambda s: s == "S")):
                    raise Fail(f"freeSpinRetrigger {r['index']}: {r['totalFs']} != {tot}")
                self.f["retriggers"] += 1
            elif self.peek() == "freeSpinRetrigger":
                raise Fail(f"retrigger with {sc} Hexbooks")
            max_hoard = max(max_hoard, hoard)
        if not self.wincap and played != tot:
            raise Fail(f"played {played} of {tot}")
        if self.pending_ts and not self.wincap:
            raise Fail("guaranteed Toad Storm due after the last spin")
        if hoard > 0 and not self.wincap:
            h = self.take("hoardPayout")
            paid = min(hoard * 100, CAP - min(self.total, CAP))
            if h["hoard"] != hoard or h["amount"] != paid or h["capped"] != (paid < hoard * 100):
                raise Fail(f"hoardPayout {h} != hoard {hoard} paid {paid}")
            self.total += hoard * 100
            self.free_win += hoard * 100
            self.f["hoard_payout"] = paid
            if self.total >= CAP:
                self.cap_event(self.total)
            e = self.take("setTotalWin")
            if e["amount"] != min(self.total, CAP):
                raise Fail(f"setTotalWin {e['index']} after cash-out: {e['amount']} != {min(self.total, CAP)}")
        elif self.peek() == "hoardPayout":
            raise Fail("hoardPayout with an empty Hoard or after the cap")
        e = self.take("freeSpinEnd")
        if e["amount"] != min(self.free_win, CAP):
            raise Fail(f"freeSpinEnd {e['amount']} != {self.free_win}")
        self.f.update(spins=played, final_fs=tot, end_stage=stage, charges=charges, hoard=hoard, max_hoard=max_hoard)


FIELDS = ["id", "payout", "csv_payout", "weight", "criteria", "bytes", "events", "bonus", "reveal_S", "base_S",
          "sneeze", "base_win", "free_win", "start_fs", "final_fs", "spins", "retriggers", "start_stage", "end_stage",
          "reach1", "reach2", "reach3", "charges", "hoard", "max_hoard", "dead_spins", "toad_mults", "toad_extra",
          "hoard_extra", "max_mult", "pond_plates", "tumbles", "wincap", "toad_win_over_cap", "toads_unused_at_cap",
          "spins_rows5", "spins_rows6", "spins_rows7", "fireball_no_lows",
          "hoard_payout", "double_hex", "guaranteed_ts", "crown_plate", "crown_held", "crown_mults", "crown_extra"]


def check_chunk(args):
    mode, items = args
    rows, fails, agg = [], [], Counter()
    for lineno, line, (lid, weight, payout) in items:
        try:
            b = json.loads(line)
        except Exception as exc:  # noqa: BLE001
            fails.append((lineno, None, f"json: {exc}"))
            continue
        rp = Replay(b, mode)
        try:
            if b["id"] != lid:
                raise Fail(f"book id {b['id']} != lookup id {lid} on line {lineno}")
            if b["payoutMultiplier"] != payout:
                raise Fail(f"payoutMultiplier {b['payoutMultiplier']} != csv payout {payout}")
            if len(line.encode("utf-8")) > 1024 * 1024:
                raise Fail("round > 1 MiB")
            rp.run()
        except Fail as exc:
            fails.append((lineno, b.get("id"), str(exc)))
            continue
        except Exception as exc:  # noqa: BLE001  - a crash in the checker is a failure to look at too
            fails.append((lineno, b.get("id"), f"checker error {type(exc).__name__}: {exc}"))
            continue
        agg.update(rp.agg)
        f = rp.f
        row = {k: f.get(k, 0) for k in FIELDS}
        row.update(id=b["id"], payout=b["payoutMultiplier"], csv_payout=payout, weight=weight, criteria=rp.crit,
                   bytes=len(line), events=len(b["events"]), sneeze=rp.sneeze, base_win=rp.base_win,
                   free_win=rp.free_win, wincap=int(rp.wincap))
        rows.append([row[k] for k in FIELDS])
    return rows, fails, agg


def read_lut(mode):
    out = []
    for line in (PUBLISH / f"lookUpTable_{mode}_0.csv").read_text(encoding="ascii").splitlines():
        a, w, p = line.split(",")
        out.append((int(a), int(w), int(p)))
    return out


def chunks(mode, lut, limit, size=100):
    with open(PUBLISH / f"books_{mode}.jsonl.zst", "rb") as fh:
        reader = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8")
        batch = []
        for n, line in enumerate(reader):
            if limit and n >= limit:
                break
            line = line.rstrip("\r\n")
            if not line:
                continue
            batch.append((n, line, lut[n] if n < len(lut) else (None, None, None)))
            if len(batch) == size:
                yield mode, batch
                batch = []
        if batch:
            yield mode, batch


def run_mode(mode, limit, workers):
    t0 = time.time()
    lut = read_lut(mode)
    OUT.mkdir(exist_ok=True)
    nrows, fails, agg = 0, [], Counter()
    with open(OUT / f"books_{mode}.csv", "w", newline="", encoding="utf-8") as fh, Pool(workers, init_worker) as pool:
        w = csv.writer(fh)
        w.writerow(FIELDS)
        for rows, f, a in pool.imap(check_chunk, chunks(mode, lut, limit), chunksize=2):
            w.writerows(rows)
            nrows += len(rows)
            fails += f
            agg.update(a)
    checked = nrows + len(fails)
    res = {"mode": mode, "books_checked": checked, "books_passed": nrows, "failures": len(fails),
           "lookup_rows": len(lut), "failure_samples": fails[:50],
           "failure_kinds": Counter(msg.split(":")[0] for _, _, msg in fails).most_common(20),
           "aggregates": dict(sorted(agg.items())), "seconds": round(time.time() - t0, 1)}
    (OUT / f"replay_{mode}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"[{mode}] books checked {checked:,}  passed {nrows:,}  failures {len(fails):,}  lookup rows {len(lut):,}  "
          f"({res['seconds']} s)", flush=True)
    for lineno, bid, msg in fails[:10]:
        print(f"   line {lineno} id {bid}: {msg}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", default="base,ante,bribe,backfire,decree,toadpocalypse")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    ok = True
    for mode in a.modes.split(","):
        r = run_mode(mode, a.limit, a.workers)
        ok &= r["failures"] == 0 and (a.limit or r["books_checked"] == r["lookup_rows"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
