# QA report (brief v3)

## Checkpoint 1: style frames (reference only, not shipped)

| Item | SF-A | SF-B | SF-C |
| --- | --- | --- | --- |
| Frame size 1920x1080, phone preview 640x360 | pass | pass | pass |
| Thumbnail test at phone size | strongest | pass | pass |
| One light direction, rim light | pass | pass | pass |
| No AI artifacts on H1 | pass | eyes read closed | pass |
| No text or letter-like glyphs | banner marks in BG | pass | rune is a letter R; banner runes |
| Symbol colors distinct | pass | pass | pass |
| Brief details on H1 (crown over one eye, blank stare) | pass | partial | pass |

Background removal: navy halos removed by the border flood fill; the blue rim glow painted into the
raw images still reads slightly translucent at the toad's lower sides. Proper cutouts with clean
alpha are part of the phase 2 pipeline (brief section 7, steps 3 and 4).

## Phase 2: H1 Archmage Croaksworth

| Section 9 item | Result |
| --- | --- |
| Sizes: 1x 128, 2x master 256, layered source | pass (script): 128x128, 256x256, PSD 1024x1024 with 7 layers (opened with psd-tools) |
| Thumbnail test and half-second read at 128 | pass in the 1920x1080 mockup: brown toad, gold crown and frame, red sash |
| One light direction, rim light, glows | pass: key top left, cyan rim; glow layer for crown and gems |
| No AI artifacts | pass on review: hands not visible, eye repainted; frame ornaments symmetric |
| Clean alpha, no halos | pass: border flood-fill key, corners fully transparent; the cyan rim is painted art, not a halo |
| Color distinct from other symbols | pass against the SF-C lows (red, blue, cyan, purple) |
| Adult and appealing | n/a for a toad; dignified, not baby-like |
| Rig-ready layers | pass: base, crown, eye, two eyelid states, glint, glow; no hidden areas needed (RIG_PLAN.md) |
| Glow layer | pass |
| No text or logos | pass on H1; the mockup still uses SF-C placeholders with a letter-like rune and banner runes (phases 4 and 5) |
| Matches the approved style frame | pass (same direction C) |
| Paint-over logged | pass (prompts.md); human paint-over still recommended |

Open: Spine project not built (no editor here); previews are rendered from the layers and the rig
plan describes the Spine setup. Meshy commercial terms not verified.
