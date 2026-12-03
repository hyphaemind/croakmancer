# Build and test the Croakmancer demo

[Project overview](../README.md) · [Play on GitHub Pages](https://arrojchino.github.io/croakmancer/)

## Build and play

From the repository root, use Node 22.16 or later, the pnpm version pinned in `package.json`,
Python 3.12, and Git LFS. Use a fresh virtual environment without a `PYTHONPATH` that points
to another studio checkout. For the public-style demo, leave `CROAKMANCER_PRIVATE_DEMO`
and `CROAKMANCER_SEAL_MIX` unset. The recorded sample provides the outcomes.

```sh
git lfs pull --include="games/croakmancer/**"
pnpm install --frozen-lockfile
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python games/croakmancer/demo/build.py
python -m http.server 8624 --bind 127.0.0.1 --directory artifacts/croakmancer/demo
```

On Windows, create the virtual environment with `py -3.12 -m venv .venv`.
Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/Scripts/activate`
in Git Bash, then run the same install and build commands.

Open `http://127.0.0.1:8624/croakmancer/`. Each build replaces the isolated output directory.
`fixture-checksums.json` records the expected SHA-256 for each generated fixture. Reloading starts
a fresh fictional session over the same recorded sample. SvelteKit generates a new build version.
The demo fetches additional recordings in pages from `demo-rounds/`. The original fixtures in
`demo/` remain available so existing builds, replay IDs and published checksums stay reproducible.

To build the play-money preview where every Hex Hour spin starts on the full 6×7 board, install the
pinned Math SDK using the commands below, then run `python games/croakmancer/demo/build.py --open-bonus`.
This build records new rounds in the SDK with all seven bonus rows enabled. The canonical sample
and the standard demo build retain their original stage progression and payouts.

## Regression checks

```sh
python -m studio_cli frontend croakmancer check
python -m studio_cli frontend croakmancer test
pnpm --filter studio-slot-core --filter studio-slot-game --filter studio-slot-pixi --filter studio-slot-audio run test
python -m pytest games/croakmancer/tests/test_demo.py -q
```

To run the math suite, initialize the pinned SDK and install its dependencies:

```sh
git submodule update --init upstream/math-sdk
python -m pip install -r requirements/math-sdk.txt
python -m pip install -e upstream/math-sdk --no-deps
python -m pytest games/croakmancer/tests/test_math.py
```

## Published fixture reference

The [Pages build at `0106c2a`](https://github.com/arrojchino/arrojchino.github.io/commit/0106c2a2677fbd9ceb3b19decfa503b9908a7914)
serves the same recorded fixtures. Use the fixture checksums to compare the round data across builds.
