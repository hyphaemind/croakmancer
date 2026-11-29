"""Build Math SDK configuration objects from game.yaml.

This is a thin, transparent mapping: every key corresponds 1:1 to an SDK concept (Config fields,
BetMode, Distribution conditions, OptimizationSetup inputs). No new math semantics are invented here;
a game's game_config.py calls ``apply_spec`` and may then override anything in Python.

YAML -> SDK mapping used by ``build_distribution``:
    reels            -> conditions["reel_weights"]   ({basegame: {BR0: 1}, freegame: {...}})
    scatter_triggers -> conditions["scatter_triggers"]
    mult_values      -> conditions["mult_values"]
    force_wincap     -> conditions["force_wincap"]
    force_freegame   -> conditions["force_freegame"]
    extra            -> merged into conditions (game-specific keys)
    win_criteria     -> Distribution(win_criteria=...)  ("wincap" means the mode's max win)
"""

from __future__ import annotations

from typing import Any


def _int_keys(mapping: dict | None) -> dict:
    return {int(k): v for k, v in (mapping or {}).items()}


def _gametype_map(config, mapping: dict | None) -> dict:
    """Translate YAML gametype keys (basegame/freegame) to the config's gametype names."""
    names = {"basegame": config.basegame_type, "freegame": config.freegame_type}
    out = {}
    for key, value in (mapping or {}).items():
        out[names.get(key, key)] = _int_keys(value) if _looks_numeric(value) else value
    return out


def _looks_numeric(value: Any) -> bool:
    return bool(isinstance(value, dict) and value and all(str(k).lstrip("-").isdigit() for k in value))


def build_paytable(config, spec) -> dict:
    win_type = spec.data["mechanics"]["win_type"]
    pay_groups: dict = {}
    paytable: dict = {}
    for sym in spec.symbols:
        for kind, payout in (sym.get("pays") or {}).items():
            if win_type in ("scatter", "cluster"):
                lo, _, hi = str(kind).partition("-")
                pay_groups[((int(lo), int(hi or lo)), sym["id"])] = float(payout)
            else:
                paytable[(int(kind), sym["id"])] = float(payout)
    if pay_groups:
        paytable = config.convert_range_table(pay_groups)
    return paytable


def special_symbols(spec) -> dict[str, list[str]]:
    specials: dict[str, list[str]] = {"wild": [], "scatter": [], "multiplier": []}
    for sym in spec.symbols:
        kind = sym.get("kind")
        if kind in ("wild", "scatter"):
            specials[kind].append(sym["id"])
        if kind == "multiplier" or sym.get("multiplier"):
            specials["multiplier"].append(sym["id"])
    for name, ids in (spec.data["mechanics"].get("special_symbols") or {}).items():
        specials.setdefault(name, [])
        specials[name].extend(i for i in ids if i not in specials[name])
    return specials


def build_distribution(config, criteria: str, dist: dict, mode_wincap: float):
    from src.config.distributions import Distribution  # noqa: PLC0415

    conditions: dict[str, Any] = {"reel_weights": _gametype_map(config, dist.get("reels"))}
    if dist.get("scatter_triggers"):
        conditions["scatter_triggers"] = _int_keys(dist["scatter_triggers"])
    if dist.get("mult_values"):
        conditions["mult_values"] = _gametype_map(config, dist["mult_values"])
    conditions["force_wincap"] = bool(dist.get("force_wincap", False))
    conditions["force_freegame"] = bool(dist.get("force_freegame", False))
    conditions.update(dist.get("extra") or {})

    win_criteria = dist.get("win_criteria")
    if win_criteria == "wincap":
        win_criteria = float(mode_wincap)
    elif win_criteria is not None:
        win_criteria = float(win_criteria)
    kwargs: dict[str, Any] = {"criteria": str(criteria), "conditions": conditions, "win_criteria": win_criteria}
    if dist.get("fixed_amt") is not None:
        kwargs["fixed_amt"] = int(dist["fixed_amt"])
    else:
        kwargs["quota"] = float(dist["quota"])
    return Distribution(**kwargs)


def build_bet_modes(config, spec) -> list:
    from src.config.betmode import BetMode  # noqa: PLC0415

    modes = []
    for name, mode in spec.bet_modes.items():
        wincap = float(mode.get("max_win", spec.math["wincap"]))
        modes.append(
            BetMode(
                name=name,
                cost=float(mode["cost"]),
                rtp=float(mode.get("rtp", spec.math["rtp"])),
                max_win=wincap,
                auto_close_disabled=bool(mode.get("auto_close_disabled", False)),
                is_feature=bool(mode.get("is_feature", mode["cost"] == 1.0)),
                is_buybonus=bool(mode.get("is_buybonus", mode["cost"] > 1.0)),
                distributions=[
                    build_distribution(config, crit, dist, wincap) for crit, dist in mode["distributions"].items()
                ],
            )
        )
    return modes


def apply_spec(config, spec) -> None:
    """Populate an SDK ``Config`` instance from a validated GameSpec."""
    mech = spec.data["mechanics"]
    math = spec.math
    config.game_id = spec.id
    config.provider_number = 0
    config.working_name = spec.data["working_name"]
    config.wincap = float(math["wincap"])
    config.win_type = mech["win_type"]
    config.rtp = float(math["rtp"])
    config.construct_paths()  # resolves to games/<id>/math/<id>/... once PATH_TO_GAMES is bound

    config.num_reels = int(spec.data["board"]["reels"])
    config.num_rows = spec.rows()
    config.paytable = build_paytable(config, spec)
    if mech["win_type"] == "lines":
        config.paylines = {i + 1: list(line) for i, line in enumerate(mech["paylines"])}
    config.include_padding = bool(mech.get("include_padding", True))
    config.special_symbols = special_symbols(spec)
    config.studio_wild_symbol = (config.special_symbols.get("wild") or ["W"])[0]
    config.studio_spec = {"id": spec.id, "mechanics": mech}

    fs = mech.get("free_spins") or {}
    triggers = fs.get("triggers") or {}
    config.freespin_triggers = {
        config.basegame_type: _int_keys(triggers.get("basegame")),
        config.freegame_type: _int_keys(triggers.get("freegame")),
    }
    config.anticipation_triggers = {
        gt: (min(t.keys()) - 1 if t else 0) for gt, t in config.freespin_triggers.items()
    }

    import os  # noqa: PLC0415

    config.reels = {}
    for name in math["reelsets"]:
        config.reels[name] = config.read_reels_csv(os.path.join(config.reels_path, f"{name}.csv"))
    padding = math.get("padding_reels") or {}
    base_set = padding.get("basegame") or next(iter(math["reelsets"]))
    free_set = padding.get("freegame") or base_set
    config.padding_reels[config.basegame_type] = config.reels[base_set]
    config.padding_reels[config.freegame_type] = config.reels[free_set]
    if math.get("padding_symbol_values"):
        config.padding_symbol_values = math["padding_symbol_values"]

    config.bet_modes = build_bet_modes(config, spec)


def build_opt_params(config, spec) -> dict:
    """Translate each mode's ``optimization`` block into the SDK OptimizationSetup dictionary."""
    from optimization_program.optimization_config import (  # noqa: PLC0415
        ConstructConditions,
        ConstructParameters,
        ConstructScaling,
        verify_optimization_input,
    )

    params: dict = {}
    for name, mode in spec.bet_modes.items():
        opt = mode.get("optimization")
        if not opt:
            continue
        conditions = {}
        for crit, cond in opt["conditions"].items():
            search = cond.get("search")
            if isinstance(search, list):
                search = tuple(search)
            conditions[str(crit)] = ConstructConditions(
                rtp=cond.get("rtp"), av_win=cond.get("av_win"), hr=cond.get("hr"), search_conditions=search
            ).return_dict()
        scaling = [
            {**s, "win_range": tuple(s["win_range"])} for s in (opt.get("scaling") or [])
        ]
        if opt.get("strategy") == "natural":
            # generate_configs still needs the fence definitions, but no Rust ranking parameters.
            params[name] = {"conditions": conditions, "scaling": [], "parameters": {}}
            continue
        p = opt["parameters"]
        params[name] = {
            "conditions": conditions,
            "scaling": ConstructScaling(scaling).return_dict(),
            "parameters": ConstructParameters(
                num_show=p["num_show"],
                num_per_fence=p["num_per_fence"],
                min_m2m=p["min_m2m"],
                max_m2m=p["max_m2m"],
                pmb_rtp=p["pmb_rtp"],
                sim_trials=p["sim_trials"],
                test_spins=p["test_spins"],
                test_weights=p["test_weights"],
                score_type=p.get("score_type", "rtp"),
            ).return_dict(),
        }
    config.opt_params = params
    verify_optimization_input(config, params)
    return params
