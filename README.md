# Croakmancer

**[Jugar la demo en vivo](https://arrojchino.github.io/croakmancer/)** · [Build and test locally](games/croakmancer/demo/README.md)

Cast spells, chain cascading matches, and meet the frog king in his royal library. The demo plays
recorded rounds with fictional credits.

| Folder | Content |
| --- | --- |
| [`docs/`](docs/) | Art brief, diagrams, and licensing review |
| [`art/`](art/) | Original art, source files, and audio masters |
| [`games/croakmancer/`](games/croakmancer/) | Game frontend, math, rules, runtime assets, event schemas, and tests |
| [`games/croakmancer/demo/`](games/croakmancer/demo/) | Recorded rounds, fixture checksums, and the demo builder |
| [`packages/`](packages/) | Shared engine sources pinned to the revision used by the game |

The game keeps its source layout from the studio so the existing math and fixture tools can find it.
Runtime assets and art sources use Git LFS. To work on the demo, hydrate the game assets with
`git lfs pull --include="games/croakmancer/**"` and follow the [build guide](games/croakmancer/demo/README.md).

The engine snapshot comes from [Slot Template at `918e46f`](https://github.com/hyphaemind/slot-template/commit/918e46fe0646621bf3d1e341612e455d6fde470f).
It includes the packages required to install, validate and build this game with the committed lockfile.
The snapshot includes the asset validator and the shared fix for checking Windows-generated reel locks.
Submit changes that apply to other games to Slot Template first and record the source revision when
updating the snapshot. The [public Pages repository](https://github.com/arrojchino/arrojchino.github.io)
publishes the built demo.
