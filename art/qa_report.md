# QA report (brief v2)

## Checkpoint 1: style anchors (reference only, not shipped)

| File | Native size | Palette | Notes |
| --- | --- | --- | --- |
| A00a_1x.png | 480x270 (16:9) | own adjusted ramps, 58 colors | direction sample, not palette locked |
| A00b_1x.png | 480x270 (16:9) | 0 colors outside palette_A00b.hex (64), 61 used | checked with a script |
| A00c_1x.png | 480x270 (16:9) | own adjusted ramps, 61 colors | direction sample, not palette locked |

Section 9 items checked by eye on A00b: light from the top left with a cool rim; hue-shifted ramps;
selective outlines (no uniform black line); characters read as adults; no text in the images; glow
spill on Ignatia (fire) and Grimsby plus chair (green).

Known open issues, fixed in the phase 2 hand pass once a direction is chosen:
- Faces are 5 to 8 px wide; expressions read but need the full hand pass.
- Expressive parameter setting shows a visible ring in the floor light pool.
- Glow masks are produced by the renderer but not exported for anchors (reference only).

## Phase 2: H1 Archmage Croaksworth

Automated (script): `H1_croaksworth_1x.png` 64x64, 0 colors outside palette.hex, binary alpha, 28
colors. `H1_idle_sheet_1x.png` 384x64 (6 frames), 0 off-palette, binary alpha. Glow pixels per frame
0, 5, 9, 13, 5, 0.

| Section 9 item | Result |
| --- | --- |
| Native size, palette only | pass (script) |
| Light direction, rim, cast shadow | pass: key from top left, cool rim on the outer right edge; no ground shadow inside the cell (by design) |
| Hue-shifted ramps, no pillow shading, banding, orphans | pass by eye at 8x; skin is a 5-step ramp |
| Selective outlines | pass: darker step of the local material, no uniform black |
| Materials | pass: wet skin sheen, gold metal with glint, velvet folds |
| Faces, eyes hand-fixed | pass: eye, mouth, nostrils hand placed |
| Reads at 1x | pass in the 960x540 mockup (brown body, gold crown, red sash) |
| Adult, believable | n/a for a toad; heavy, old, official |
| Glow mask | pass: glint only |
| No text | pass |
| Matches anchor | pass: same palette, light and outline rules as A00b |
| Hand edits logged | pass (prompts.md) |

Mockup note: background, reel frame and UI in `H1_mockup.png` are placeholders until phases 5 and 6.
