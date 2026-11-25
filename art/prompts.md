# Prompt log (brief v2)

Method: no image generator is used, so there are no Midjourney prompts, seeds or `_raw` outputs.
Every asset is painted in code with the `pixel-art-8bit` skill (`hyphaemind/slot-studio/skills/
pixel-art-8bit`, toolkit `pixellight.py`): materials and shapes per character, hand-placed faces
and props, then lighting (warm key from the top left, cool rim, point lights with color spill),
selective outlines and glow masks. The "prompt" of each asset is its source function. If the user
later wants Midjourney output, prompts get written from section 3 and the code version is used as
the `--sref` anchor.

v1 art (flat 40x40 NES look) is in `art/_v1_archive/`, untouched, used only for character ideas.

## Checkpoint 1: style direction, palette, anchor

Source: `art/_src/anchors_v2.py`. Lineup of the five premiums in the contest hall, 480x270 crop of
the 960x540 native canvas so the characters stay at their real 64x64 symbol size. Exports: 1x
master and 2x preview.

- **A00a Rich 16-bit:** saturation x1.18, brighter, firm dark outlines, flat-ish light, no rim, no
  light shafts.
- **A00b Cinematic HD pixel (recommended):** full lighting model, cool moonlight rim, candle light
  tinting the wall warm, moonlight shafts, Ignatia lit orange from below by her bucket, Grimsby's
  eyes and his chair tinting green.
- **A00c Dark storybook:** world desaturated to x0.6, contrast x1.25, coherent stone grain, stronger
  vertical falloff; fire, spell glow and gold keep full saturation.

Parameter test (code analog of `--raw --stylize 50` / `--stylize 150` / `--stylize 300`, run on
A00b in `art/_anchor/param_test/`): restrained (ambient 0.34, diffuse 0.7, lights x0.7), standard,
expressive (ambient 0.18, diffuse 1.1, lights x1.4, light texture). Choice: pending the user.

Palette proposal: `art/_anchor/palette_A00b.hex`, 64 colors, 13 hue-shifted ramps (ink 5, stone 6,
wood 5, toad 5, gold 5, red 5, velvet 5, skin 5, moss 5, beige 5, water 4, fire 5, glow 4). Shown in
`palette_ramps.png`. Becomes `palette.hex` after approval.

Review passes (vision, at 4x):
1. First render. Fixed: speckle noise from per-pixel dither on characters (dither off), rim too
   bright and wrapping the whole silhouette, Mossbeard's beard a flat white blob (own darker
   material plus wavy folds), Gerald's cloud plus vertical rain reading as a trash can (wider cloud,
   slanted drops, splashes), Grimsby's hand reading as a trident, warts too noisy, steam as popcorn
   (translucent wisps), candle halos quantizing into rings (warm tint zone).
2. Ignatia's bun read as a white hat: smaller, darker, moved to the back of the head. Rim removed
   from bottom edges.
3. A00c background read as TV static: grain changed to one value per 3x2 cell.
