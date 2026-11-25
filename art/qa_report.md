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

## Phase 3: premiums H2 to H5

Automated (script, all frames of each idle sheet):

| Asset | Size | Frames | Off-palette | Binary alpha | Colors (frame 0) | Glow px |
| --- | --- | --- | --- | --- | --- | --- |
| H2_ignatia | 64x64 | 8 | 0 | yes | 33 | 160 (fire) |
| H3_grimsby | 64x64 | 8 | 0 | yes | 20 | 17 (eyes, chair eyes, wisp) |
| H4_mossbeard | 64x64 | 8 | 0 | yes | 47 | 10 (windows) |
| H5_gerald | 64x64 | 6 | 0 | yes | 32 | 1 (wand tip) |

Section 9 by eye at 8x and 1x: key light from the top left and cool rim on all four; firelight on
Ignatia and green light on Grimsby and the chair; selective outlines; materials read (wet cloth, wood
grain, moss, knit, cloud); faces, hands and eyes hand placed; adult proportions (wrinkles, beards,
tall robes); no text. Readability: the five premiums separate at 1x by silhouette and main color
(brown toad, red robe with fire, black hood and chair, grey beard in green, beige cardigan).

Open: faces at this size carry 1 to 2 px expressions (Gerald's apologetic smile is subtle); the
rim light draws a thin cool line down Ignatia's face edge. Both can be pushed in a later pass.

## Grotesque direction: H1 and H2

Automated (script, every idle frame): H1 64x64, 6 frames, 0 colors outside the new palette.hex,
binary alpha, 33 colors, glow 4 px (crown jewel). H2 64x64, 8 frames, 0 off-palette, binary alpha,
34 colors, glow 160 px (fire). H2 loop seamless (frame 8 equals frame 0).

Section 9 by eye at 8x and 1x: key light top left, darker rim, deep shadows; ramps hue-shifted;
selective outlines; materials (wet skin, tarnished metal, soaked cloth, wood, fire); faces hand
placed; adult (aged skin, wrinkles, tall gaunt figure); no text; no blood, wounds or gore (eye veins
are 1 px muted red lines on yellowed whites). Both still read at 1x by silhouette and main color.

Open: H2's robe silhouette is still a simple cone; H1's grotesque detail is subtle at 1x (by
design, it pays off at 2x and in the win loop). H3 to H5 still exist only in the cinematic archive.

## Character restart, step 1

Automated: the four busts are 64x64, 0 colors outside the new palette.hex (56), binary alpha, 29 to
31 colors each. Files: `art/_anchor/step1/` (`*_1x.png`, `*_4x.png`, `step1_sheet.png`, H2 glow mask
for the fire).

| Variant | R1 face | R2 skin | R3 eyes | R4 mouth | R5 warp | R6 dissonance | R7 palette | R8 limits | Weakest point |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 mild | 5 | 5 | 6 | 6 | 4 | 7 | 8 | 10 | reads as a creepy but normal toad; no feature pushed |
| H1 strong | 6 | 6 | 7 | 8 | 6 | 8 | 8 | 10 | pores and mottling vanish at 1x |
| H1 extreme | 7 | 7 | 8 | 9 | 7 | 7 | 8 | 10 | slack-jaw grin reads more manic than proud; busy between the eyes |
| H2 extreme | 6 | 6 | 7 | 7 | 8 | 8 | 8 | 10 | face skin flatter than the toad's; hair reads as a grey cap |

Limits checked by eye: no blood, wounds or gore (red appears only as eye veins, eye rims and gums);
all adult; no real-person likeness.
