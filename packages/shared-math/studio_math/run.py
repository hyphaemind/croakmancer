"""Run a title's math pipeline with the official Math SDK (executed in its own process).

    python -m studio_math.run games/<id> --profile development [--modes base,bonus] [--optimize|--no-optimize]

Pipeline (same order as the SDK sample run.py files):
  1. load + validate game.yaml, bind the SDK to games/<id>/math, import the game's GameConfig/GameState
  2. remove stale lookUpTable_<mode>_0.csv for re-simulated modes (the SDK only creates _0 when it is
     missing, so a previous optimisation would otherwise survive a new simulation and mismatch the books)
  3. src.state.run_sims.create_books(...) with zstd compression (publish format)
  4. src.write_data.write_configs.generate_configs(gamestate)
  5. optional: per-mode weighting (SDK Rust optimiser by default, natural if opted in), then generate_configs again
  6. independent publish-file validation + statistics (studio_math.publish_validator)
  7. reports in artifacts/<id>/math/<profile>/: math-statistics.json, math-validation.json,
     math-report.md, run-manifest.json (inputs, hashes, SDK commit, timings)

Each game runs in a separate interpreter because SDK games import their modules by bare name
(``from gamestate import GameState``); isolating processes keeps titles independent.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from studio_math import optimizer, sdk_bridge
from studio_math.publish_validator import validate_publish_dir
from studio_math.report import write_reports
from studio_schemas.game_schema import load_game


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(game_dir: Path, profile: str, modes: list[str] | None, optimize: bool | None,
        skip_sims: bool = False, threads: int | None = None) -> int:
    spec = load_game(game_dir)
    for issue in spec.issues:
        print(issue)
    if spec.errors:
        print(f"game.yaml has {len(spec.errors)} error(s); aborting.")
        return 2
    prof = spec.data["profiles"][profile]
    modes = modes or list(spec.bet_modes)
    unknown = [m for m in modes if m not in spec.bet_modes]
    if unknown:
        print(f"unknown modes {unknown}")
        return 2
    threads = threads or int(prof.get("threads", 1))
    batching = int(prof.get("batching", 1))
    do_opt = prof.get("optimize", False) if optimize is None else optimize

    sdk_bridge.prepare_game_imports(spec.sdk_game_dir)
    from game_config import GameConfig  # noqa: PLC0415  (resolved from games/<id>/math/<id>)
    from gamestate import GameState  # noqa: PLC0415
    from src.state.run_sims import create_books  # noqa: PLC0415
    from src.write_data.write_configs import generate_configs  # noqa: PLC0415

    sdk_bridge.rebind_loaded_modules()
    started = time.time()
    config = GameConfig()
    if do_opt:
        # Like the SDK samples (OptimizationSetup before generate_configs): math_config.json, which the
        # Rust optimiser reads, is written from config.opt_params by generate_configs.
        from studio_math.config_builder import build_opt_params  # noqa: PLC0415

        build_opt_params(config, spec)
    gamestate = GameState(config)
    publish = Path(config.publish_path)
    timings: dict[str, float] = {}

    if not skip_sims:
        for mode in modes:
            stale = publish / f"lookUpTable_{mode}_0.csv"
            if stale.exists():
                stale.unlink()
        num_sim_args = {m: int(prof["sims"][m]) for m in modes}
        t = time.time()
        create_books(gamestate, config, num_sim_args, batching, threads, True, False)
        timings["simulation_s"] = round(time.time() - t, 1)
    generate_configs(gamestate)

    opt_runs = []
    if do_opt:
        log_dir = Path(config.library_path) / "optimization_logs"
        for mode in modes:
            if mode not in config.opt_params:
                print(f"[{mode}] no optimization block in game.yaml; keeping simulated weights")
                continue
            t = time.time()
            mode_spec = spec.bet_modes[mode]
            if mode_spec["optimization"].get("strategy") == "natural":
                from studio_math.natural_weights import run_mode

                print(f"[{mode}] fitting deterministic natural weights ...", flush=True)
                opt_runs.append(run_mode(Path(config.library_path), mode, mode_spec,
                                         mode_spec.get("rtp", spec.math["rtp"])))
            else:
                print(f"[{mode}] running SDK optimiser ...", flush=True)
                opt_runs.append(optimizer.run_mode(config, mode, int(prof.get("optimizer_threads", threads)),
                                                   spec.math_dir, log_dir))
            timings[f"optimize_{mode}_s"] = round(time.time() - t, 1)
        generate_configs(gamestate)

    expected = {name: {"cost": float(m["cost"]), "max_win": float(m.get("max_win", spec.math["wincap"]))}
                for name, m in spec.bet_modes.items()}
    custom_events = set((spec.data.get("events") or {}).get("custom", {}) or {})
    report = validate_publish_dir(publish, custom_events, expected)
    timings["total_s"] = round(time.time() - started, 1)

    reels_lock = spec.sdk_game_dir / "reels" / "reels.lock.json"
    manifest = {
        "game": spec.id,
        "profile": profile,
        "modes_simulated": [] if skip_sims else modes,
        "sims": {m: int(prof["sims"][m]) for m in modes},
        "threads": threads,
        "batching": batching,
        "optimized": bool(opt_runs),
        "optimizer_runs": opt_runs,
        "versions": spec.data["versions"],
        "math_sdk_commit": sdk_bridge.sdk_commit(),
        "python": sys.version.split()[0],
        "inputs": {
            "game.yaml": sha256(spec.path),
            "reels.lock.json": sha256(reels_lock) if reels_lock.exists() else None,
            **{f"reels/{p.name}": sha256(p) for p in sorted((spec.sdk_game_dir / "reels").glob("*.csv"))},
        },
        "outputs": {p.name: sha256(p) for p in sorted(publish.iterdir()) if p.is_file()},
        "timings": timings,
    }
    out_dir = write_reports(spec, profile, report, manifest)
    print(f"Reports: {out_dir}")
    for m in report.modes:
        s = m.stats
        if s:
            print(f"  [{m.name}] cost {m.cost:g}x  RTP {s.rtp:.4%}  hit 1 in {s.hit_frequency_1_in:.2f}  "
                  f"max {s.max_win_x:,.2f}x  std {s.std:.2f}  books {m.books:,}")
        for e in m.errors:
            print(f"  ERROR [{m.name}] {e}")
    for e in report.errors:
        print(f"  ERROR {e}")
    gc = report.game_checks
    for c in gc.get("critical_failures", []):
        print(f"  CRITICAL {c}")
    print("Publish files valid." if report.ok else "Publish files INVALID.")
    return 0 if report.ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="studio_math.run")
    ap.add_argument("game_dir", type=Path)
    ap.add_argument("--profile", default="development")
    ap.add_argument("--modes", default="")
    ap.add_argument("--threads", type=int)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--optimize", dest="optimize", action="store_true", default=None)
    group.add_argument("--no-optimize", dest="optimize", action="store_false")
    ap.add_argument("--skip-sims", action="store_true", help="only regenerate configs/optimise/validate")
    a = ap.parse_args(argv)
    modes = [m for m in a.modes.split(",") if m] or None
    return run(a.game_dir, a.profile, modes, a.optimize, a.skip_sims, a.threads)


if __name__ == "__main__":
    sys.exit(main())
