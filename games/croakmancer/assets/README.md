# Croakmancer runtime assets

The root `art/` directory holds the approved source, layered artwork, raw takes, review sheets, and sound masters. Runtime exports live here. SvelteKit and Storybook serve `runtime/` as their static root, so runtime URLs start with `./assets/`.

From the Croakmancer repository root, use an interpreter with Pillow WebP support:

```sh
python games/croakmancer/assets/src/sync_from_art_repo.py --source .
python games/croakmancer/assets/src/sync_from_art_repo.py --source . --check
```

The source path can also be passed in `CROAKMANCER_ART_REPO`. `--check` verifies file bytes, paths, licensing inventory, and the derived development-audio exclusion list. The generic factory asset scanner defaults to `frontend/static/assets`, so use this title's sync check to cover the actual shipped source directory. Manifest paths are relative to the title folder.

The game uses 256 px static reel symbols and per-symbol additive glows. The environment is built from separate normal and glow plates plus sprite-sheet ambient loops. The CSS frame uses the F1 nine-slice and the separate Citadel gate export. The selected graphic logo is the art exception; card names, labels, values, and amounts are rendered by the UI.

ElevenLabs-derived cues are for local development/demo only. They are marked `commercial_use: false` with `ElevenLabs paid plan, see LEGAL_REVIEW.md`. The production-mode static adapter removes these files from the build and the matching sound definitions are disabled there. This does not imply release clearance for the title or for public distribution of its demo.

## Book adapter

`frontend/src/game/presentation.ts` exposes `croakEffects.spellCast(ctx, segment)`, `toadDrop(ctx, {reel,row,multiplier})`, `toadToPond(ctx, absoluteHoard, position?)`, `meterCharge(ctx, absoluteCharge, limit?)`, and `stageUp(ctx, stage)`. Pass the book's supplied data, with zero-based reels and SDK-padded (one-based visible) rows. The wheel accepts `fireball`, `swirl`, `toad`, or `smoke`; its input is never spun to select an outcome. The title config adapts the validated Croakmancer book events to these hooks without replacing their math agent's structural handlers. The `reveal` bridge swaps a cached fixed-mask ReelSet when the book's actual padded column depth changes. Standard `freeSpinEnd` resets the title display and returns to the base-depth mask. Motion rigs and standalone flipbook sources remain in the art repo.

The dev page can load the local fixtures with `?fixture=1`. Use the [recorded demo builder](../demo/README.md)
to verify the sampled rounds and guided feature.
