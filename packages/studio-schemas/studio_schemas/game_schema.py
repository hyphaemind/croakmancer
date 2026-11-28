"""game.yaml loading and semantic validation.

game.yaml is the single source of truth for a title's identity, board, symbols, paytable, bet modes,
simulation profiles, languages, social-mode support, asset manifest location and release status.
The JSON Schema next to this file (game.schema.json) gives editors autocompletion; this module is
the authoritative validator (it also enforces the Stake Engine publishing limits that can be checked
before any simulation is run).

Limits come from https://stake-engine.com/docs/approval-guidelines/math-verification and
https://stake-engine.com/docs/math/math-file-format (captured 2026-11-21).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from studio_schemas.social import find_restricted

SCHEMA_VERSION = 1
SUPPORTED_LANGUAGES = {
    "ar", "da", "de", "en", "es", "fi", "fr", "hi", "id", "ja", "ko", "pl", "pt", "ru", "tr", "vi", "zh",
}
RELEASE_STATES = [
    "concept", "in_development", "qa", "release_candidate", "submitted", "approved", "live", "retired",
]
FROZEN_STATES = {"submitted", "approved", "live"}
LEGAL_STATES = {"LEGAL_REVIEW_PENDING", "CLEARED", "BLOCKED"}
SYMBOL_KINDS = {"high", "low", "wild", "scatter", "multiplier", "special", "blank"}
WIN_TYPES = {"lines", "ways", "scatter", "cluster"}
MODE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
GAME_ID_RE = re.compile(r"^[a-z][a-z0-9-]{2,40}$")
SYMBOL_ID_RE = re.compile(r"^[A-Z][A-Z0-9]{0,5}$")

RTP_MIN, RTP_MAX = 0.960, 0.967          # critical test: every mode's RTP
MAX_WIN_CRITICAL = 1_000_000              # critical test: max payout multiplier
MAX_WIN_RISK = 100_000                    # non-critical risk limit
MAX_COST_CRITICAL = 50_000                # critical test: max cost multiplier
MAX_COST_RISK = 5_000                     # non-critical risk limit
MAX_MODES = 20
MIN_PRODUCTION_SIMS = 100_000             # SDK/docs: 100k+ simulations per mode for production


@dataclass
class Issue:
    severity: str  # "error" | "warning"
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.severity.upper():7} {self.path}: {self.message}"


@dataclass
class GameSpec:
    path: Path
    data: dict[str, Any]
    issues: list[Issue] = field(default_factory=list)

    @property
    def root(self) -> Path:
        return self.path.parent

    @property
    def id(self) -> str:
        return self.data["id"]

    @property
    def title(self) -> str:
        return self.data["title"]

    @property
    def math(self) -> dict[str, Any]:
        return self.data["math"]

    @property
    def symbols(self) -> list[dict[str, Any]]:
        return self.data["symbols"]

    @property
    def bet_modes(self) -> dict[str, dict[str, Any]]:
        return self.data["math"]["bet_modes"]

    @property
    def math_dir(self) -> Path:
        """Folder bound as the Math SDK's PATH_TO_GAMES for this title."""
        return self.root / "math"

    @property
    def sdk_game_dir(self) -> Path:
        """SDK-shaped game folder (games/<id>/math/<id>), as the SDK expects games/<game_id>/."""
        return self.math_dir / self.id

    @property
    def frontend_dir(self) -> Path:
        return self.root / "frontend"

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "warning"]

    def rows(self) -> list[int]:
        board = self.data["board"]
        rows = board["rows"]
        return list(rows) if isinstance(rows, list) else [int(rows)] * int(board["reels"])

    def symbol(self, sym_id: str) -> dict[str, Any] | None:
        return next((s for s in self.symbols if s["id"] == sym_id), None)


def load_game(path: str | Path, validate: bool = True) -> GameSpec:
    """Load games/<id>/game.yaml (or the folder containing it)."""
    p = Path(path)
    if p.is_dir():
        p = p / "game.yaml"
    with p.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    spec = GameSpec(path=p.resolve(), data=data)
    if validate:
        spec.issues = validate_game(data, spec.root)
    return spec


def _num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _hundredths_ok(value: float) -> bool:
    return abs(round(value * 100) - value * 100) < 1e-9


def validate_game(data: dict[str, Any], root: Path | None = None) -> list[Issue]:
    issues: list[Issue] = []

    def err(path: str, msg: str) -> None:
        issues.append(Issue("error", path, msg))

    def warn(path: str, msg: str) -> None:
        issues.append(Issue("warning", path, msg))

    if data.get("schema_version") != SCHEMA_VERSION:
        err("schema_version", f"must be {SCHEMA_VERSION}")

    gid = data.get("id")
    if not isinstance(gid, str) or not GAME_ID_RE.match(gid):
        err("id", "must match ^[a-z][a-z0-9-]{2,40}$ (lowercase slug)")
    if root is not None and isinstance(gid, str) and root.name != gid:
        err("id", f"must equal the folder name ({root.name})")

    for key in ("title", "working_name", "description"):
        if not isinstance(data.get(key), str) or not data.get(key, "").strip():
            err(key, "required non-empty string")
    title = str(data.get("title", ""))
    if re.search(r"stake", title, re.IGNORECASE) or re.search(r"stake", str(data.get("working_name", "")), re.I):
        err("title", "must not contain Stake branding")
    if re.search(r"[&'\u2019]|[^\x00-\x7f]", title):
        warn("title", "avoid &, apostrophes and accents (they do not display correctly on Stake)")

    status = data.get("status") or {}
    if status.get("release") not in RELEASE_STATES:
        err("status.release", f"must be one of {RELEASE_STATES}")
    if status.get("legal") not in LEGAL_STATES:
        err("status.legal", f"must be one of {sorted(LEGAL_STATES)}")
    if not isinstance(status.get("real_money_approved"), bool):
        err("status.real_money_approved", "required boolean")

    versions = data.get("versions") or {}
    for key in ("game", "math", "frontend"):
        if not re.match(r"^\d+\.\d+\.\d+$", str(versions.get(key, ""))):
            err(f"versions.{key}", "semantic version required (MAJOR.MINOR.PATCH)")

    board = data.get("board") or {}
    reels = board.get("reels")
    if not isinstance(reels, int) or not 1 <= reels <= 10:
        err("board.reels", "integer between 1 and 10")
        reels = 0
    rows = board.get("rows")
    row_list = rows if isinstance(rows, list) else ([rows] * reels if isinstance(rows, int) else [])
    if not row_list or len(row_list) != reels or not all(isinstance(r, int) and 1 <= r <= 12 for r in row_list):
        err("board.rows", "integer (1-12) or list of integers with one entry per reel")

    symbols = data.get("symbols") or []
    ids: set[str] = set()
    kinds: dict[str, str] = {}
    if not symbols:
        err("symbols", "at least one symbol required")
    for i, sym in enumerate(symbols):
        p = f"symbols[{i}]"
        sid = sym.get("id")
        if not isinstance(sid, str) or not SYMBOL_ID_RE.match(sid):
            err(f"{p}.id", "uppercase alphanumeric, 1-6 chars, starting with a letter (SDK reel CSV format)")
            continue
        if sid in ids:
            err(f"{p}.id", f"duplicate symbol id {sid}")
        ids.add(sid)
        kind = sym.get("kind")
        kinds[sid] = kind
        if kind not in SYMBOL_KINDS:
            err(f"{p}.kind", f"must be one of {sorted(SYMBOL_KINDS)}")
        if not isinstance(sym.get("name"), str):
            err(f"{p}.name", "required")
        for k, v in (sym.get("pays") or {}).items():
            if not _num(v) or v <= 0 or not _hundredths_ok(float(v)):
                err(f"{p}.pays.{k}", "positive multiplier with at most 2 decimals (payouts are hundredths of the bet)")

    mech = data.get("mechanics") or {}
    win_type = mech.get("win_type")
    if win_type not in WIN_TYPES:
        err("mechanics.win_type", f"must be one of {sorted(WIN_TYPES)}")
    if win_type == "lines":
        lines = mech.get("paylines")
        if not isinstance(lines, list) or not lines:
            err("mechanics.paylines", "lines games need a non-empty list of paylines")
        else:
            for n, line in enumerate(lines):
                if not isinstance(line, list) or len(line) != reels:
                    err(f"mechanics.paylines[{n}]", f"must list one row index per reel ({reels})")
                elif row_list and any((not isinstance(r, int)) or r < 0 or r >= row_list[x] for x, r in enumerate(line)):
                    err(f"mechanics.paylines[{n}]", "row index outside the board")
            if len({tuple(x) for x in lines if isinstance(x, list)}) != len(lines):
                err("mechanics.paylines", "duplicate payline")
    for sym in symbols:
        for k in (sym.get("pays") or {}):
            if win_type in ("lines", "ways") and not (isinstance(k, int) and 2 <= k <= max(reels, 2)):
                err(f"symbols.{sym.get('id')}.pays", f"{win_type} pays are keyed by symbol count (2..{reels})")

    fs = mech.get("free_spins") or {}
    if fs.get("enabled"):
        triggers = fs.get("triggers") or {}
        if not triggers.get("basegame"):
            err("mechanics.free_spins.triggers.basegame", "required when free spins are enabled")
        if not any(k == "scatter" for k in kinds.values()):
            err("mechanics.free_spins", "a scatter symbol is required to trigger free spins")

    math = data.get("math") or {}
    rtp = math.get("rtp")
    if not isinstance(rtp, (int, float)) or isinstance(rtp, bool) or not RTP_MIN <= rtp <= RTP_MAX:
        err("math.rtp", f"target RTP must be within {RTP_MIN:.3f}-{RTP_MAX:.3f} (critical test)")
    wincap = math.get("wincap")
    if not isinstance(wincap, (int, float)) or isinstance(wincap, bool) or wincap <= 0:
        err("math.wincap", "positive max win multiplier required")
    elif wincap > MAX_WIN_CRITICAL:
        err("math.wincap", f"exceeds {MAX_WIN_CRITICAL:,}x (critical test)")
    elif wincap > MAX_WIN_RISK:
        warn("math.wincap", f"exceeds {MAX_WIN_RISK:,}x: fails a non-critical risk check (lower bet templates)")
    if math.get("volatility") not in {"low", "medium", "medium-high", "high", "very-high"}:
        err("math.volatility", "one of low, medium, medium-high, high, very-high")

    reelsets = math.get("reelsets") or {}
    if not reelsets:
        err("math.reelsets", "at least one reel set required")
    for name, rs in reelsets.items():
        weights = (rs or {}).get("weights") or {}
        unknown = [s for s in weights if s not in ids]
        if unknown:
            err(f"math.reelsets.{name}.weights", f"unknown symbols {unknown}")
        if not isinstance(rs.get("length"), int) or rs["length"] < 20:
            err(f"math.reelsets.{name}.length", "integer >= 20")
        runs = rs.get("runs") or {}
        if runs and not all(str(k).isdigit() and int(k) >= 1 and isinstance(v, (int, float)) and v >= 0 for k, v in runs.items()):
            err(f"math.reelsets.{name}.runs", "map of run length (>= 1) to weight (>= 0)")

    modes = math.get("bet_modes") or {}
    if not modes:
        err("math.bet_modes", "at least one bet mode required")
    if len(modes) > MAX_MODES:
        err("math.bet_modes", f"at most {MAX_MODES} modes")
    seen: set[str] = set()
    costs = []
    social = (data.get("social") or {}).get("supported", False)
    for name, mode in modes.items():
        p = f"math.bet_modes.{name}"
        if not MODE_NAME_RE.match(str(name)):
            err(p, "mode name: letters, digits, - and _, max 32 chars")
        if str(name).lower() in seen:
            err(p, "mode names must be unique ignoring case")
        seen.add(str(name).lower())
        if social and find_restricted(str(name).replace("_", " ").replace("-", " ")):
            err(p, f"mode name contains social-mode restricted terms {find_restricted(str(name))}")
        cost = mode.get("cost")
        if not _num(cost) or cost < 1:
            err(f"{p}.cost", "cost multiplier must be >= 1")
            continue
        costs.append(cost)
        if cost > MAX_COST_CRITICAL:
            err(f"{p}.cost", f"exceeds {MAX_COST_CRITICAL:,}x (critical test)")
        elif cost > MAX_COST_RISK:
            warn(f"{p}.cost", f"exceeds {MAX_COST_RISK:,}x (non-critical risk check)")
        dists = mode.get("distributions") or {}
        if not dists:
            err(f"{p}.distributions", "at least one distribution (criteria) required")
        quota = sum(float((d or {}).get("quota", 0)) for d in dists.values())
        if dists and abs(quota - 1.0) > 0.02:
            warn(f"{p}.distributions", f"quotas sum to {quota:.3f}; the SDK normalises them but 1.0 is clearer")
        for crit, d in dists.items():
            for gametype, sets in ((d or {}).get("reels") or {}).items():
                for rs_name in sets:
                    if rs_name not in reelsets:
                        err(f"{p}.distributions.{crit}.reels.{gametype}", f"unknown reel set {rs_name}")
        opt = mode.get("optimization") or {}
        conds = opt.get("conditions") or {}
        strategy = opt.get("strategy", "sdk")
        if strategy not in ("sdk", "natural"):
            err(f"{p}.optimization.strategy", "expected sdk or natural")
        if strategy == "natural":
            if not conds or opt.keys() - {"strategy", "conditions", "natural"}:
                err(f"{p}.optimization", "natural requires conditions; SDK scaling/ranking is not applied")
            for crit, cond in conds.items():
                if not _num(cond.get("rtp")) or cond["rtp"] < 0:
                    err(f"{p}.optimization.conditions.{crit}.rtp", "explicit nonnegative RTP required")
                if "search" in cond and not _num(cond["search"]):
                    err(f"{p}.optimization.conditions.{crit}.search", "use a fixed payout or omit for segmented criteria")
                if "hr" in cond and cond['hr'] != 'x' and (not _num(cond['hr']) or cond['hr'] < 1):
                    err(f"{p}.optimization.conditions.{crit}.hr", "expected a frequency >= 1 or x")
            settings = opt.get("natural", {})
            if not isinstance(settings, dict) or settings.keys() - {"criteria"} or not isinstance(settings.get("criteria", {}), dict):
                err(f"{p}.optimization.natural", "expected a criteria mapping")
            else:
                for crit, cfg in settings.get("criteria", {}).items():
                    path = f"{p}.optimization.natural.criteria.{crit}"
                    if crit not in conds:
                        err(path, "unknown criterion")
                    if not isinstance(cfg, dict) or cfg.keys() - {"tilt", "cap"} or cfg.get("tilt", "linear") not in ("linear", "log", "capped"):
                        err(path, "expected linear, log or capped tilt")
                    elif cfg.get("tilt") == "capped" and (not _num(cfg.get("cap")) or cfg["cap"] <= 0):
                        err(path, "capped tilt requires positive cap in base bets")
                    elif "cap" in cfg and cfg.get("tilt") != "capped":
                        err(path, "cap only applies to capped tilt")
        if conds and set(conds) != set(dists):
            err(f"{p}.optimization.conditions", "keys must match the mode's distribution criteria")
    if costs and min(costs) != 1.0:
        err("math.bet_modes", "the cheapest mode must cost 1.0x (critical test: base mode)")

    profiles = data.get("profiles") or {}
    for pname in ("development", "production"):
        prof = profiles.get(pname)
        if not prof:
            err(f"profiles.{pname}", "required")
            continue
        sims = prof.get("sims") or {}
        for m in sims:
            if m not in modes:
                err(f"profiles.{pname}.sims.{m}", "unknown bet mode")
        for m in modes:
            if m not in sims:
                err(f"profiles.{pname}.sims", f"missing simulations for mode {m}")
            elif pname == "production" and sims[m] < MIN_PRODUCTION_SIMS:
                err(f"profiles.production.sims.{m}", f"production needs >= {MIN_PRODUCTION_SIMS:,} simulations")
        threads, batch = prof.get("threads", 1), prof.get("batching", 1)
        for m, n in sims.items():
            if isinstance(n, int) and isinstance(threads, int) and isinstance(batch, int):
                if n % (threads * batch) != 0:
                    err(f"profiles.{pname}.sims.{m}", f"{n} must be divisible by threads*batching ({threads * batch})")

    langs = data.get("languages") or []
    if "en" not in langs:
        err("languages", "English (en) is required")
    bad = [lang for lang in langs if lang not in SUPPORTED_LANGUAGES]
    if bad:
        err("languages", f"unsupported language codes {bad}")

    assets = data.get("assets") or {}
    if not assets.get("manifest"):
        err("assets.manifest", "path to the asset manifest is required")
    elif root is not None and not (root / assets["manifest"]).exists():
        err("assets.manifest", f"{assets['manifest']} not found")

    return issues
