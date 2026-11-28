"""`studio demo <id>`: a self-contained, static play-money demo for sharing and manual QA.

    artifacts/<id>/demo/site/
      index.html, app/, assets/   `vite build --mode demo` (FixtureTransport, no RGS, DEMO banner)
      demo/                       real SDK books drawn from the publish files
      storybook/                  static Storybook (unless --no-storybook)

The demo build is separate from the release build: `__STUDIO_DEMO__` is false in `vite build`, so the
fixture transport is tree-shaken out of release builds (`studio package` fails if its marker appears).
Outcomes still come from real books; the browser never generates results. Not for real-money use.
"""

from __future__ import annotations

import json
import os
import random
import shutil
from collections.abc import Callable
from pathlib import Path

from studio_cli import frontend
from studio_cli.registry import ARTIFACTS, STUDIO_ROOT, StudioError
from studio_math.publish_validator import iter_jsonl_zst

DEFAULT_PER_MODE = {"base": 400}
FALLBACK_PER_MODE = 80


def sample_books(spec, per_mode: dict[str, int], seed: int = 1) -> dict:
    """Draw books with replacement, proportionally to their lookup-table weights (like the RGS does)."""
    publish = spec.sdk_game_dir / "library" / "publish_files"
    index_path = publish / "index.json"
    if not index_path.exists():
        raise StudioError(f"no publish files; run `studio math {spec.id}` first")
    index = json.loads(index_path.read_text(encoding="utf-8"))
    rng = random.Random(seed)
    modes, costs = {}, {}
    for mode in index["modes"]:
        name = mode["name"]
        rows = [tuple(int(x) for x in ln.split(",")) for ln in (publish / mode["weights"]).read_text(encoding="utf-8").splitlines() if ln.strip()]
        n = per_mode.get(name, FALLBACK_PER_MODE)
        picks = rng.choices(range(len(rows)), weights=[r[1] for r in rows], k=n)
        wanted = set(picks)
        found: dict[int, dict] = {}
        for i, raw in enumerate(iter_jsonl_zst(publish / mode["events"])):
            if i in wanted:
                book = json.loads(raw)
                found[i] = {"id": book["id"], "payoutMultiplier": book["payoutMultiplier"], "events": book["events"]}
                if len(found) == len(wanted):
                    break
        modes[name] = [found[i] for i in picks]
        costs[name] = float(mode["cost"])
    return {"game": spec.id, "math_version": spec.data["versions"]["math"], "modeCosts": costs, "modes": modes,
            "note": "Play-money demo: books sampled by weight from the published math. Not for real-money use."}


def write_demo_books(site: Path, books: dict) -> None:
    folder = site / "demo"
    folder.mkdir(exist_ok=True)
    (folder / "books.json").write_text(json.dumps(books, separators=(",", ":")), encoding="utf-8")


def build_demo(spec, per_mode: dict[str, int] | None = None, storybook: bool = True, out: Path | None = None,
               books_path: Path | None = None, *,
               books_writer: Callable[[Path, dict], None] = write_demo_books) -> Path:
    """Build locally, optionally reusing a captured sample instead of resampling current math."""
    site = out or (ARTIFACTS / spec.id / "demo" / "site")
    books = json.loads(books_path.read_bytes()) if books_path else None
    if books is not None and books.get("game") != spec.id:
        raise StudioError(f"captured demo books do not match {spec.id}")
    if site.exists():
        shutil.rmtree(site)
    os.environ["STUDIO_BUILD_DIR"] = str(site)
    try:
        code = frontend.run_script(spec, "build", ["--mode", "demo"])
    finally:
        os.environ.pop("STUDIO_BUILD_DIR", None)
    if code != 0 or not (site / "index.html").exists():
        raise StudioError(f"demo build failed or did not write {site}")
    if books is None:
        books = sample_books(spec, {**DEFAULT_PER_MODE, **(per_mode or {})})
    books_writer(site, books)
    if storybook:
        if frontend.run_script(spec, "build-storybook", []) != 0:
            raise StudioError("storybook build failed")
        shutil.copytree(spec.frontend_dir / "storybook-static", site / "storybook")
    # GitHub Pages: serve files and folders starting with "_" as-is.
    (site / ".nojekyll").write_text("", encoding="utf-8")
    counts = ", ".join(f"{m} {len(b)}" for m, b in books["modes"].items())
    size = sum(p.stat().st_size for p in site.rglob("*") if p.is_file())
    print(f"Demo site: {site.relative_to(STUDIO_ROOT)}  ({size / 1024 / 1024:.1f} MiB; books: {counts})")
    return site
