# Build and test the Croakmancer demo

[Project overview](../README.md) · [Play on GitHub Pages](https://arrojchino.github.io/croakmancer/)

## Build and publish in GitHub Actions

Open [Croakmancer CI](https://github.com/hyphaemind/croakmancer/actions/workflows/ci.yml) and choose
**Run workflow** on `main`. Leave **publish_pages** off to run the checks and store the 6×7
play-money build in the `croakmancer-pages` artifact. That artifact is also produced by
successful CI runs on pushes and pull requests.

For a public update, an owner of [the Pages repository](https://github.com/arrojchino/arrojchino.github.io)
must authorize a fine-grained token for that repository with **Contents: Read and write**.
Save it as `CROAKMANCER_PAGES_TOKEN` in the
[`croakmancer-pages` environment](https://github.com/hyphaemind/croakmancer/settings/environments)
in the source repository. Then run Croakmancer CI on `main` with **publish_pages** on.

After the frontend and math tests pass, Actions commits the artifact to `croakmancer/` in the
public repository. The [Pages workflow](https://github.com/arrojchino/arrojchino.github.io/actions/workflows/pages.yml)
deploys that commit. Croakmancer CI checks the deployed
[`deployment.json`](https://arrojchino.github.io/croakmancer/deployment.json) for the source SHA.
If the public deploy fails at startup, the owner of the Pages repository can investigate that run
and rerun the Pages workflow after fixing it.


## Build variants

- **Pages artifact** uses `build.py --open-bonus` with the pinned Math SDK. It generates recorded Hex Hour rounds that start on the full 6×7 board.
- **Canonical demo** uses `build.py` and the committed [recorded sample](reference-books.json). Stage progression and payouts stay as recorded. CI compares its output against the [fixture checksums](fixture-checksums.json).

Both variants are built by [Croakmancer CI](https://github.com/hyphaemind/croakmancer/actions/workflows/ci.yml). The builder places the static site in `artifacts/croakmancer/demo/croakmancer/`. The site loads additional recorded rounds in pages from `demo-rounds/`; it keeps the original `demo/` fixtures for existing replay IDs and checksums.

The [historical Pages build at `0106c2a`](https://github.com/arrojchino/arrojchino.github.io/commit/0106c2a2677fbd9ceb3b19decfa503b9908a7914) serves the canonical fixtures.
