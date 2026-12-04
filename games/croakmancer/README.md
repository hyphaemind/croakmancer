# Croakmancer

Cast spells, chain cascading matches, and meet the frog king in his royal library.

**[Play on GitHub Pages](https://arrojchino.github.io/croakmancer/)** · [Build and publish in GitHub Actions](demo/README.md#build-and-publish-in-github-actions)

The browser demo replays recorded rounds with fictional credits. The GitHub Actions Pages artifact opens Hex Hour on the full 6×7 board. The canonical fixtures retain stage progression.

## Project map

| If you want to… | Start here |
| --- | --- |
| Change the game screen, controls, or effects | [Frontend game code](frontend/src/game/) and [frontend tests](frontend/tests/) |
| Understand the board, symbols, and features | [Design spec](design/DESIGN_SPEC.md) and [game configuration](game.yaml) |
| Work on the art or audio | [Art direction](design/ART_DIRECTION.md), [asset guide](assets/README.md), and [asset manifest](assets/manifest.yaml) |
| Understand event payloads or title math | [Event schemas](events/README.md), [math documentation](math/README.md), and [math tests](tests/test_math.py) |
| Verify the recorded demo data | [Saved rounds](demo/reference-books.json) and [fixture checksums](demo/fixture-checksums.json) |
| Check release status | [Release notes](release/README.md) |

## Source and release notes

- [Art sources](../../art/) and [licensing review](../../docs/LEGAL_REVIEW.md) stay in the source repository. Runtime images and audio use Git LFS. Release validation rejects placeholder assets.
- The game uses a snapshot of [Slot Template at `918e46f`](https://github.com/hyphaemind/slot-template/commit/918e46fe0646621bf3d1e341612e455d6fde470f). Keep reusable engine changes in Slot Template and record the source revision when updating the snapshot.
- The recovery included the dock and feature cards (`fb6fa1f` → `8bd6dd3`), the board and portraits (`815319a` → `d5dc713`), the portrait intro (`3184604` → `b794d0f`), and the round receipt (`14f8620` → `bb11877`). Commit `bc795c4` separated the dock from the board at 1280 × 720.
- [Release records](release/README.md) track approved versions separately from the recorded demo.
