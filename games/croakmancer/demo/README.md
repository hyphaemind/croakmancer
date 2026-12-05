# Build and test the Croakmancer demo

[Project overview](../README.md) · [Play on GitHub Pages](https://arrojchino.github.io/croakmancer/)

## Build and publish in GitHub Actions

[Croakmancer CI](https://github.com/hyphaemind/croakmancer/actions/workflows/ci.yml) builds the 6×7 play-money demo on pull requests and on `main`. Successful runs keep the static build in the `croakmancer-pages` artifact.

Select **GitHub Actions** as the source in the [repository’s Pages settings](https://github.com/hyphaemind/croakmancer/settings/pages). Once enabled, successful `main` runs deploy the validated artifact and check the source revision in the published `deployment.json`. Use **Run workflow** on `main` to publish again on demand.

## Build variants

- **Pages artifact** uses `build.py --open-bonus` with the pinned Math SDK. It generates recorded Hex Hour rounds that start on the full 6×7 board.
- **Canonical demo** uses `build.py` and the committed [recorded sample](reference-books.json). Stage progression and payouts stay as recorded. CI compares its output against the [fixture checksums](fixture-checksums.json).

Both variants are built by [Croakmancer CI](https://github.com/hyphaemind/croakmancer/actions/workflows/ci.yml). The builder places the static site in `artifacts/croakmancer/demo/croakmancer/`. The site loads additional recorded rounds in pages from `demo-rounds/`; it keeps the original `demo/` fixtures for existing replay IDs and checksums.

The [historical Pages build at `0106c2a`](https://github.com/arrojchino/arrojchino.github.io/commit/0106c2a2677fbd9ceb3b19decfa503b9908a7914) serves the canonical fixtures.
