# Croakmancer phase 8 mockups

| Scene | Landscape (1920 x 1080) | Portrait (1080 x 1920) |
| --- | --- | --- |
| Base, 6 x 5 | `final_base_L.png` | `final_base_P.png` |
| Bonus stage 3, 6 x 7 | `final_bonus_stage3_L.png` | `final_bonus_stage3_P.png` |

The 2 x 2 `contact_sheet.png` shows base on top and stage 3 below, with landscape on the left and portrait on the right.

## Build

From the repository root:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/mockups/build_mockups.py
```

Requires Pillow, NumPy, Node, and headless Microsoft Edge. The script reads the finalized assets and keeps its output and temporary gate render files under `art/mockups/`.

## Composition

- The hall uses BG1a-e. Stage 3 uses BG2-red and BG2b-e with the shared background pipeline's stage tint, atmosphere, and additive glows. An exposure lift and a feathered reduction in upper swamp-layer coverage reveal the blood-red storm and lightning. A red pass ties the environment and gate together while the reel slate stays subdued and symbol colors stay intact.
- The stone gate uses the Citadel's `buildGate()`. The F1 reel frame, U1/P1/M1 panels, U2 controls, W1 Hex Wheel, chosen stacked wordmark, and committed Citadel symbols supply the foreground art. Stage 3 uses the G2 rainbow win banner and all nine large M1 candle pips are lit.
- The stage 3 banner dims two full reel rows. Five Hex Toads remain visible with script-drawn `x2`, `x5`, `x10`, `x25`, and `x100` values. Three X6 sparkles stay on visible winning cells and are clipped to the reel opening. The X4 lightning accent sits behind the HUD, away from the candle panel.
- Landscape keeps 128 px cells. Portrait uses 152 px cells for base (118.75%) and 144 px for stage 3 (112.5%). The portrait header pairs one enlarged Croakus throne figure with the Hex Wheel, with no arch finial figure. Royal Hoard and Backfire Candles share one strip below the board. The portrait controls end 60 px above the bottom, with the footer treatment running to the screen edge.
- Script-drawn text uses OFL Cinzel and Cinzel Decorative. Small HUD labels use at least 22 px in landscape and 28 px in portrait. The reel layouts and displayed values illustrate the composition; they are not computed by the game engine.

## Verification

Visually reviewed all four renders for storm visibility, clear candle-panel edges, readable multipliers, and label fit. The builder asserts canvas size, opaque alpha, board geometry, and the unobscured toad and sparkle placements. All five PNGs passed Pillow integrity checks and reproduced byte-for-byte on a second build.
