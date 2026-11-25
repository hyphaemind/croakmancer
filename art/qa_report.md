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
