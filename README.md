<h1 align="center"><img src="https://media.githubusercontent.com/media/hyphaemind/croakmancer/main/games/croakmancer/assets/runtime/assets/branding/royal-wordmark.webp" alt="Croakmancer" width="460"></h1>

<p align="center">
  <strong><a href="https://hyphaemind.github.io/croakmancer/">Try the live demo</a></strong>
</p>

A gothic fantasy scatter-pays slot set in King Croakus's royal spell library, built for Stake Engine with **Svelte 5**, **PixiJS 8**, and an audited **Python math & replay pipeline**.

## Game Overview

- **Grid & Pay Model:** `6×5` scatter pays (`8+` matching symbols anywhere) with cascading tumbles; expands to `6×6` at Stage 2 and `6×7` at Stage 3 during **Hex Hour**.
- **Math (`0.4.0`):** `96.2000%` RTP across all bet modes, high volatility, `10,000×` base-bet max win cap.
- **Core Mechanics:**
  - **Royal Sneeze (Base):** `5%` base-spin trigger firing Fireball or Transmute before evaluation.
  - **Hex Wheel (Hex Hour):** Opens every bonus spin with Fireball, Transmute, Toad Storm, Dud, or Double Hex.
  - **Backfire Candles & Royal Hoard:** Dead Hex Hour spins charge candles (`3/6/9` for Stages `1/2/3`, `+3` spins each, guaranteed Toad Storm after stage-up) while dead-spin Hex Toads feed the Royal Hoard that multiplies Stage `1+` wins, doubles at Stage 2, and pays out at bonus end.
  - **Bet Modes:** Base (`1×`), Royal Petition ante (`1.25×`), Bribe the King (`120×`), Royal Decree (`645×`), and Toadpocalypse Now (`835×` with sticky Crown Toad).

## Monorepo Architecture

| Path | Responsibility |
| --- | --- |
| `games/croakmancer/` | Title source of truth (`game.yaml`), Svelte 5 + PixiJS 8 frontend (`frontend/`), Python math & independent audit (`math/`), recorded demo builder & Playwright smoke suite (`demo/`), asset manifest (`assets/`), and design specs (`design/`). |
| `packages/slot-core/` | RGS session state machine, book event types, and math/format utilities. |
| `packages/slot-pixi/` | PixiJS 8 reel engine, responsive layout, particle showers, and scene staging. |
| `packages/slot-game/` | Controller bridging `slot-core`, `slot-pixi`, `slot-audio`, and Svelte presentation. |
| `packages/slot-ui/` | Shared accessible UI primitives (`Dialog`, `InfoPanel`, `AutoplayDialog`, `BetSelector`, `LoadingScreen`, `ReplayBar`). |
| `packages/slot-animation/`, `packages/slot-audio/` | Clock/tween primitives and dual-channel Web Audio playback. |
| `packages/rgs-mock/`, `packages/asset-pipeline/`, `packages/studio-schemas/` | Local RGS mock server, manifest/release asset verification (`verify.mjs`), and JSON Schema definitions. |
| `packages/shared-math/`, `packages/studio-cli/` | Shared Python math helpers and the `studio_cli` validation/build/packaging CLI. |
| `art/` | Production art masters, DragonBones rigs, QA audit (`art/qa/`), and raw generation provenance (`art/_raw/`). |
| `docs/` | Third-party licensing and legal review records (`docs/LEGAL_REVIEW.md`). |

## Prerequisites & Quickstart

Requirements: **Node.js 22**, **pnpm**, **Python 3.12**, and **Git LFS**.

```bash
# 1. Clone, initialize the pinned math SDK submodule, and hydrate runtime LFS assets
git clone https://github.com/hyphaemind/croakmancer.git
cd croakmancer
git submodule update --init upstream/math-sdk
git lfs pull --include="games/croakmancer/**"

# 2. Install JS workspace dependencies and Python tooling
pnpm install --frozen-lockfile
python -m pip install -e '.[dev]'
```

### Common Verification Commands

```bash
# Validate game.yaml schema and frontend/package checks & unit tests
python -m studio_cli validate croakmancer --profile development
pnpm --filter './packages/*' -r --if-present run check
pnpm --filter './packages/*' -r --if-present run test
python -m studio_cli frontend croakmancer check
python -m studio_cli frontend croakmancer test
python -m pytest games/croakmancer/tests/test_demo.py

# Build the standalone RGS target (non-demo, no dev audio)
python -m studio_cli frontend croakmancer build

# Build the recorded play-money demo & run Playwright desktop/mobile smoke tests
python games/croakmancer/demo/build.py --open-bonus
python -m pip install playwright==1.56.0
python games/croakmancer/demo/browser_smoke.py

# Run math verification against the pinned Stake Engine SDK
python -m pip install -r requirements/math-sdk.txt
python -m pip install -e upstream/math-sdk --no-deps
python -m pytest games/croakmancer/tests/test_math.py -rs
```

## Documentation

- [Four-Layer Design Specification](games/croakmancer/design/DESIGN_SPEC.md)
- [Art Direction](games/croakmancer/design/ART_DIRECTION.md)
- [Math 0.4.0 Independent Audit](games/croakmancer/math/audit/AUDIT.md)
- [AI & Third-Party Legal Review](docs/LEGAL_REVIEW.md)
- [Release Packaging Guide](games/croakmancer/release/README.md)
