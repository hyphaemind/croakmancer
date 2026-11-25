# QA report

Pass or fail per asset against brief section 9. Automated checks: `pixelkit.qa_image` (native size,
palette-only colors, binary alpha).

## Phase 1: A00 style anchor (reference only, not shipped)

| File | Size | Palette only | Alpha | Colors used | Notes |
| --- | --- | --- | --- | --- | --- |
| A00_style_anchor_endesga-32_1x.png | 320x180 ok | pass | pass | 29 | |
| A00_style_anchor_dawnbringer-32_1x.png | 320x180 ok | pass | pass | 27 | candle halos map to green (automatic mapping) |
| A00_style_anchor_resurrect-32_1x.png | 320x180 ok | pass | pass | 26 | walls turn maroon, beard turns purple (automatic mapping) |
| A00_style_anchor_1x.png | 320x180 ok | n/a (reference colors) | pass | | unconstrained reference |

Manual checks on the character drafts: 1 px dark outline, light from the top left, every character
reads as an adult (beards, wrinkles, tall robes), no text or brands in the images. Final symbol QA
happens per asset from phase 2.
