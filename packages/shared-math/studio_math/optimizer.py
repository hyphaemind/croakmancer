"""Run the SDK's Rust optimisation algorithm without writing into the upstream tree.

Upstream ``OptimizationExecution`` writes ``optimization_program/src/setup.toml`` inside the SDK and
hardcodes ``path_to_games = "../games/"``. The studio instead:
  1. builds the pinned optimiser once with CARGO_TARGET_DIR=.cache/optimizer-target,
  2. writes the same setup.toml (same keys, same values from the game's opt_params) into
     .cache/optimizer-runs/<game>/<mode>/src/setup.toml with ``path_to_games`` pointing at
     games/<id>/math (the binary joins path_to_games/<game_name>/library/...),
  3. runs the binary with that run folder as its working directory (it reads ./src/setup.toml).
The optimiser writes library/optimization_files/* and library/publish_files/lookUpTable_<mode>_0.csv
exactly as it does upstream.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

import toml

from studio_math.sdk_bridge import STUDIO_ROOT, UPSTREAM_MATH

TARGET_DIR = STUDIO_ROOT / ".cache" / "optimizer-target"
RUNS_DIR = STUDIO_ROOT / ".cache" / "optimizer-runs"


def cargo_executable() -> str | None:
    found = shutil.which("cargo")
    if found:
        return found
    candidate = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")) / "bin" / (
        "cargo.exe" if os.name == "nt" else "cargo"
    )
    return str(candidate) if candidate.exists() else None


def binary_path() -> Path:
    return TARGET_DIR / "release" / ("PigFarmRust.exe" if os.name == "nt" else "PigFarmRust")


def build_optimizer() -> Path:
    cargo = cargo_executable()
    if not cargo:
        raise RuntimeError("cargo not found: install Rust (https://rustup.rs) to run the SDK optimiser")
    env = {**os.environ, "CARGO_TARGET_DIR": str(TARGET_DIR)}
    manifest = UPSTREAM_MATH / "optimization_program" / "Cargo.toml"
    subprocess.run([cargo, "build", "--release", "--quiet", "--manifest-path", str(manifest)], env=env, check=True)
    exe = binary_path()
    if not exe.exists():
        raise RuntimeError(f"optimiser build finished but {exe} is missing")
    return exe


def run_mode(config, mode: str, threads: int, math_dir: Path, log_dir: Path) -> dict:
    """Optimise one bet mode. ``config.opt_params`` must be populated (see config_builder)."""
    exe = binary_path() if binary_path().exists() else build_optimizer()
    params = dict(config.opt_params[mode]["parameters"])
    params.update({
        "game_name": config.game_id,
        "path_to_games": str(math_dir.resolve()),
        "run_1000_batch": False,
        "bet_type": mode,
        "threads_for_fence_construction": threads,
        "threads_for_show_construction": threads,
    })
    run_dir = RUNS_DIR / config.game_id / mode
    (run_dir / "src").mkdir(parents=True, exist_ok=True)
    (run_dir / "src" / "setup.toml").write_text(toml.dumps(params), encoding="utf-8")
    log_dir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    proc = subprocess.run([str(exe)], cwd=run_dir, capture_output=True, text=True)
    (log_dir / f"optimizer_{mode}.log").write_text(proc.stdout + "\n--- stderr ---\n" + proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"optimiser failed for mode {mode} (exit {proc.returncode}); see {log_dir}")
    return {"mode": mode, "seconds": round(time.time() - started, 1), "setup": params}
