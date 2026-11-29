"""`studio` command line interface.

    studio list
    studio new <id> [--title "..."]
    studio validate <id> [--profile development]
    studio math <id> [--profile development|production] [--modes base,bonus] [--optimize|--no-optimize]
                     [--generate-reels [--force]] [--skip-sims]
    studio fixtures <id> [--profile development]
    studio frontend <id> [dev|build|check|test|storybook|build-storybook]
    studio test <id> [--skip-frontend]
    studio package <id> [--profile production]
    studio release-check <id> [--profile production]
    studio build-all [--profile development]
    studio rgs-mock <id> [--port 8787]
    studio perf <id> [--devices phone,desktop] [--spins 10] [--skip-build]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from studio_cli import registry
from studio_cli.registry import STUDIO_ROOT, StudioError


def _py() -> str:
    return sys.executable


def run_cmd(cmd: list[str], cwd: Path | None = None, env: dict | None = None) -> int:
    print("$ " + " ".join(str(c) for c in cmd), flush=True)
    return subprocess.call(cmd, cwd=cwd or STUDIO_ROOT, env={**os.environ, **(env or {})})


# ----------------------------------------------------------------------------------------------
def cmd_list(a: argparse.Namespace) -> int:
    dirs = registry.game_dirs()
    if getattr(a, "ids", False):  # machine-readable: one id per line (CI loops)
        for d in dirs:
            print(d.name)
        return 0
    if not dirs:
        print("No games yet. Create one with: studio new <id>")
        return 0
    header = (f"{'id':22} {'title':22} {'type':6} {'RTP':>7} {'cap':>8} {'release':16} {'legal':21} "
              f"{'math':6} {'dev math':9} {'prod math':9}")
    print(header)
    print("-" * len(header))
    for d in dirs:
        spec = registry.load(str(d))
        data = spec.data
        status = data.get("status", {})

        def state(profile: str) -> str:
            rep = registry.last_report(spec.id, profile)
            return "-" if rep is None else ("valid" if rep.get("ok") else "INVALID")

        print(f"{spec.id:22} {data.get('title', '')[:22]:22} {data.get('mechanics', {}).get('win_type', '?'):6} "
              f"{data.get('math', {}).get('rtp', 0):>7.2%} {data.get('math', {}).get('wincap', 0):>7,}x "
              f"{status.get('release', '?'):16} {status.get('legal', '?'):21} "
              f"{data.get('versions', {}).get('math', '?'):6} {state('development'):9} {state('production'):9}"
              + ("" if not spec.errors else f"  ({len(spec.errors)} game.yaml errors)"))
    return 0


def cmd_new(a: argparse.Namespace) -> int:
    from studio_cli import frontend  # noqa: PLC0415
    from studio_math.reels import generate_all  # noqa: PLC0415

    target = registry.create_game(a.id, a.title)
    print(f"Created {target.relative_to(STUDIO_ROOT)} from games/_template")
    spec = registry.load(a.id)
    if spec.errors:
        for e in spec.errors:
            print(e)
        return 1
    rep = generate_all(spec)
    print(f"Generated reel sets {list(rep['sets'])} (seed {rep['seed']})")
    frontend.write_generated(spec)
    print("Generated frontend config (frontend/src/generated/game.ts)")
    if not a.no_install:
        if run_cmd(["pnpm", "install", "--prefer-offline"]):
            print("pnpm install failed; run it manually before `studio frontend`.")
    print(f"""
Next steps for {a.id}:
  1. Edit games/{a.id}/game.yaml (theme, symbols, paytable, reels, modes) and design/GDD.md.
  2. studio math {a.id} --generate-reels --force   # after changing reel recipes
  3. studio math {a.id} --profile development       # quick simulation + validation report
  4. studio fixtures {a.id}                          # real SDK books -> Storybook fixtures
  5. studio frontend {a.id} storybook                # inspect symbols, components, events
  6. studio rgs-mock {a.id}  +  studio frontend {a.id} dev
     open http://localhost:5173/?sessionID=dev&rgs_url=127.0.0.1:8787&lang=en&currency=USD
  7. studio test {a.id}  /  studio release-check {a.id}
Legal status is LEGAL_REVIEW_PENDING; see docs/LICENSING_AND_IP_REVIEW.md before reusing any asset.""")
    return 0


def cmd_validate(a: argparse.Namespace) -> int:
    from studio_cli.validate import validate_game  # noqa: PLC0415

    result = validate_game(registry.load(a.game), a.profile, release=a.release)
    result.print()
    return 0 if result.ok else 1


def cmd_math(a: argparse.Namespace) -> int:
    spec = registry.load(a.game)
    if spec.errors:
        for e in spec.errors:
            print(e)
        return 2
    if a.generate_reels:
        from studio_math.reels import generate_all  # noqa: PLC0415

        try:
            rep = generate_all(spec, force=a.force)
        except FileExistsError as exc:
            print(exc)
            return 2
        for name, info in rep["sets"].items():
            print(f"  {name}: {info['file']} sha256 {info['sha256'][:12]}")
        if not a.profile_given:
            return 0
    cmd = [_py(), "-m", "studio_math.run", str(spec.root), "--profile", a.profile]
    if a.modes:
        cmd += ["--modes", a.modes]
    if a.optimize is True:
        cmd.append("--optimize")
    elif a.optimize is False:
        cmd.append("--no-optimize")
    if a.skip_sims:
        cmd.append("--skip-sims")
    if a.threads:
        cmd += ["--threads", str(a.threads)]
    return run_cmd(cmd)


def cmd_fixtures(a: argparse.Namespace) -> int:
    from studio_cli.fixtures import export_fixtures  # noqa: PLC0415

    out = export_fixtures(registry.load(a.game), a.profile, a.per_mode)
    print(f"Wrote {out.relative_to(STUDIO_ROOT)}")
    return 0


def cmd_frontend(a: argparse.Namespace) -> int:
    from studio_cli import frontend  # noqa: PLC0415

    return frontend.run_script(registry.load(a.game), a.script, a.extra)


def cmd_test(a: argparse.Namespace) -> int:
    from studio_cli import frontend  # noqa: PLC0415

    spec = registry.load(a.game)
    code = run_cmd([_py(), "-m", "pytest", str(spec.root / "tests"), "-q", "-p", "no:cacheprovider"])
    if not a.skip_frontend:
        for script in ("check", "test"):
            code |= frontend.run_script(spec, script, [])
    print("TESTS PASSED" if code == 0 else "TESTS FAILED")
    return code


def cmd_package(a: argparse.Namespace) -> int:
    from studio_cli.package import package_game  # noqa: PLC0415

    result = package_game(registry.load(a.game), a.profile, skip_build=a.skip_build, force=a.force, draft=a.draft)
    print(result.summary())
    return 0 if result.ok else 1


def cmd_release_check(a: argparse.Namespace) -> int:
    from studio_cli.release_check import release_check  # noqa: PLC0415

    report = release_check(registry.load(a.game), a.profile, run_tests=not a.no_tests, draft=a.draft)
    return 0 if report["ok"] else 1


def cmd_build_all(a: argparse.Namespace) -> int:
    from studio_cli import frontend  # noqa: PLC0415

    results = {}
    for d in registry.game_dirs():
        gid = d.name
        print(f"\n===== {gid} =====", flush=True)
        steps = {
            "math": run_cmd([_py(), "-m", "studio_math.run", str(d), "--profile", a.profile]),
            "tests": run_cmd([_py(), "-m", "pytest", str(d / "tests"), "-q", "-p", "no:cacheprovider"]),
        }
        spec = registry.load(gid)
        steps["fixtures"] = cmd_fixtures(argparse.Namespace(game=gid, profile=a.profile, per_mode=6))
        steps["frontend_build"] = frontend.run_script(spec, "build", [])
        results[gid] = {k: ("ok" if v == 0 else f"failed ({v})") for k, v in steps.items()}
    print("\n" + json.dumps(results, indent=2))
    return 0 if all(v == "ok" for r in results.values() for v in r.values()) else 1


def cmd_demo(a: argparse.Namespace) -> int:
    from studio_cli.demo import build_demo  # noqa: PLC0415

    per_mode = dict(item.split("=", 1) for item in a.books.split(",")) if a.books else {}
    build_demo(registry.load(a.game), {k: int(v) for k, v in per_mode.items()}, storybook=not a.no_storybook)
    return 0


def cmd_rgs_mock(a: argparse.Namespace) -> int:
    from studio_rgs_mock.server import serve  # noqa: PLC0415

    serve(registry.load(a.game), a.port, a.profile, a.balance)
    return 0


def cmd_perf(a: argparse.Namespace) -> int:
    from studio_cli import perf  # noqa: PLC0415

    devices = [d.strip() for d in a.devices.split(",") if d.strip()]
    unknown = [d for d in devices if d not in perf.BUDGETS["decoded_images_mib"]]
    if unknown:
        raise StudioError(f"unknown device(s) {unknown}; use phone, tablet, desktop")
    cpu = {"phone": a.cpu if a.cpu is not None else 4.0, "tablet": a.cpu if a.cpu is not None else 2.0, "desktop": a.cpu if a.cpu is not None else 1.0}
    return perf.run(registry.load(a.game), devices, a.spins, cpu, skip_build=a.skip_build)


# ----------------------------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="studio", description="stake-slot-studio game factory")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("list", help="list registered games")
    s.add_argument("--ids", action="store_true", help="print only game ids, one per line")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("new", help="create a game from games/_template")
    s.add_argument("id")
    s.add_argument("--title")
    s.add_argument("--no-install", action="store_true", help="skip pnpm install")
    s.set_defaults(func=cmd_new)

    s = sub.add_parser("validate", help="validate game.yaml, assets, reels, publish files, i18n")
    s.add_argument("game")
    s.add_argument("--profile", default="development")
    s.add_argument("--release", action="store_true", help="release rules: no placeholder assets")
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("math", help="simulate/optimise/validate math with the official SDK")
    s.add_argument("game")
    s.add_argument("--profile", default=None)
    s.add_argument("--modes", default="")
    s.add_argument("--threads", type=int)
    g = s.add_mutually_exclusive_group()
    g.add_argument("--optimize", dest="optimize", action="store_true", default=None)
    g.add_argument("--no-optimize", dest="optimize", action="store_false")
    s.add_argument("--generate-reels", action="store_true")
    s.add_argument("--force", action="store_true")
    s.add_argument("--skip-sims", action="store_true")
    s.set_defaults(func=cmd_math)

    s = sub.add_parser("fixtures", help="export representative SDK books as frontend fixtures")
    s.add_argument("game")
    s.add_argument("--profile", default="development")
    s.add_argument("--per-mode", type=int, default=6)
    s.set_defaults(func=cmd_fixtures)

    s = sub.add_parser("frontend", help="run a frontend script (dev, build, check, test, storybook, build-storybook)")
    s.add_argument("game")
    s.add_argument("script", nargs="?", default="dev")
    s.add_argument("extra", nargs=argparse.REMAINDER)
    s.set_defaults(func=cmd_frontend)

    s = sub.add_parser("test", help="math tests + frontend type-check and unit tests")
    s.add_argument("game")
    s.add_argument("--skip-frontend", action="store_true")
    s.set_defaults(func=cmd_test)

    s = sub.add_parser("package", help="build a release folder (frontend + math + reports + submission)")
    s.add_argument("game")
    s.add_argument("--profile", default="production")
    s.add_argument("--skip-build", action="store_true", help="reuse the existing frontend build")
    s.add_argument("--force", action="store_true", help="overwrite an existing (unapproved) release folder")
    s.add_argument("--draft", action="store_true", help="allow placeholder assets; writes <version>-draft (not submittable)")
    s.set_defaults(func=cmd_package)

    s = sub.add_parser("release-check", help="run every critical check and write a readable report")
    s.add_argument("game")
    s.add_argument("--profile", default="production")
    s.add_argument("--no-tests", action="store_true")
    s.add_argument("--draft", action="store_true", help="check the --draft package (placeholder assets allowed)")
    s.set_defaults(func=cmd_release_check)

    s = sub.add_parser("build-all", help="math + tests + fixtures + frontend build for every game")
    s.add_argument("--profile", default="development")
    s.set_defaults(func=cmd_build_all)

    s = sub.add_parser("demo", help="static play-money demo site (real books, no RGS) + Storybook")
    s.add_argument("game")
    s.add_argument("--books", default="", help="books per mode, e.g. base=400,bonus=80")
    s.add_argument("--no-storybook", action="store_true")
    s.set_defaults(func=cmd_demo)

    s = sub.add_parser("rgs-mock", help="serve a local mock RGS backed by the game's publish files")
    s.add_argument("game")
    s.add_argument("--port", type=int, default=8787)
    s.add_argument("--profile", default="development")
    s.add_argument("--balance", type=float, default=1000.0)
    s.set_defaults(func=cmd_rgs_mock)

    s = sub.add_parser("perf", help="load time, frame times and memory of a real build in a headless browser")
    s.add_argument("game")
    s.add_argument("--devices", default="phone,desktop", help="comma list of phone, tablet, desktop")
    s.add_argument("--spins", type=int, default=10)
    s.add_argument("--cpu", type=float, default=None, help="CPU slowdown factor (default: phone 4, tablet 2, desktop 1)")
    s.add_argument("--skip-build", action="store_true", help="reuse artifacts/<id>/perf/build")
    s.set_defaults(func=cmd_perf)
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.command == "math":
        args.profile_given = args.profile is not None
        args.profile = args.profile or "development"
    try:
        code = args.func(args)
    except StudioError as exc:
        print(f"error: {exc}", file=sys.stderr)
        code = 2
    sys.exit(code)
