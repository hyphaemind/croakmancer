# Citadel boards

The board is HTML/CSS with inline SVG architecture and runtime text. The PNGs are browser captures. Stage III is a layout proof, not a final bonus environment. Bet, Cast, and Autoplay use local demo state; Buy Bonus and Settings navigate to the existing menu pages.

| Open `board.html` with | Capture | Composition |
| --- | --- | --- |
| `?layout=a` | `base_A.png` | Gilded Court: amber hall and left astrolabe |
| `?layout=b` | `base_B.png` | Emerald Chapel: cooler hall and right astrolabe |
| `?layout=bonus` | `bonus_fit.png` | Stage III: 768×896 grid and separate HUD |
| `?layout=a&proclamation=1` | `proclamation.png` | Royal Proclamation, two trumpets, seeded confetti |

Each layout has a carved pointed portal with full-height piers against the reels and the same painted king centered above them. The three-tier iron candelabrum has **0 of 9** flames lit in the base layouts; Stage III lights all **9 of 9**. The portal is behind the reels and does not clip or cover any cell.

## Rerender

From the repo root run `node art/citadel/board-render.mjs` with Node 22+. It opens Edge/Chromium via CDP and serves the board and actual menus on a temporary shared loopback origin so their SVG fragments load. Set `CHROMIUM_PATH` to override the default Windows Edge executable or non-Windows `chromium`. The script captures all four PNGs at 1920×1080, DPR 1, and asserts reel dimensions, pier and king geometry, unobstructed cells, charge and flame counts, symbol selection, control visibility, actual menu navigation, and the 1440×900 letterbox. No package install or external service is needed for capture.

For manual capture, run `python -m http.server 8765 --bind 127.0.0.1 --directory art/citadel`, open `http://127.0.0.1:8765/board.html` with the desired query, and capture the viewport at 1920×1080 CSS pixels, DPR 1, and 100% zoom.

## Plates and masks

- `board-hall-{1,2}.webp` derive from `../_raw/v3b/hall_{1,2}.png`. `board-hall-retouch.py` removes floating candle silhouettes while preserving the lighting and stained glass. Rebuild with Python, NumPy, and `opencv-python-headless`.
- `board-throne_1.webp` isolates painted Croaksworth from `../_raw/v3b/throne_1.png` and replaces its baked candle with a mirrored brass finial. `board-architecture.js` and `board-architecture.css` supply the portal and iron candelabrum.
- Reels use approved `H1_wise.png`, SF-C `L1`, `L2`, and `S` alpha cutouts, and the original transparent `board-diamond-stone.svg` (no baked lettering). No H2. Rebuild the alpha cutouts with Pillow: `python art/citadel/board-cutouts.py`.
- `crest.png` supplies the masthead, banners, and proclamation seal. The brass astrolabe, lily font, and trumpets are inline SVG.
