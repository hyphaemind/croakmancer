# Croakmancer

**[Jugar la demo actual](https://croakmancer-42.novashade.chatgpt.site/croakmancer/)** (revisión privada) · [Build and test locally](games/croakmancer/demo/README.md)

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

The engine snapshot starts from [Slot Template at `918e46f`](https://github.com/hyphaemind/slot-template/commit/918e46fe0646621bf3d1e341612e455d6fde470f).
It includes the packages required to install, validate and build this game with the committed lockfile,
plus the shared demo, asset validation and reel lock patches from the recovery.
Submit changes that apply to other games to Slot Template first and record the source revision when
updating the snapshot. The current review demo uses the full 6×7 play-money bonus and the
frontend at [`d20879b`](https://github.com/hyphaemind/croakmancer/commit/d20879beebc4e05b0c5304e99505a591f56ee070).
The [older public demo](https://arrojchino.github.io/croakmancer/) is hosted by the
[Pages repository](https://github.com/arrojchino/arrojchino.github.io).

The recovered UI includes the four Hermes worktree changes for the dock and feature cards
(`fb6fa1f` → `8bd6dd3`), the charcoal board and portraits (`815319a` → `d5dc713`),
the portrait intro (`3184604` → `b794d0f`), and the round receipt (`14f8620` → `bb11877`).
The follow-up `bc795c4` keeps the dock clear of the board at 1280 × 720.

Development and the recorded demo can use placeholder assets. Release validation inspects the
actual runtime inventory and requires every placeholder to be resolved. The technical frontend build
does not grant publication approval.
