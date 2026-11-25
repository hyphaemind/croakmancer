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

## Phase 2: H1 Archmage Croaksworth

Approval: the user answered "Continue" twice after the checkpoint 1 summary without naming a pick;
taken as approval of the recommendation (A00b, standard lighting, the 64-color palette). Any other
pick means redoing this phase.

Palette locked in `art/_anchor/palette.hex` (64 colors, byte-identical to `palette_A00b.hex`). One
change before locking: the toad ramp moved from hue 40 / sat 0.42 to hue 24 / sat 0.50 / top 0.58 /
shift 12, because Croaksworth read khaki-olive instead of brown. The anchors were re-rendered with it.

Source: `art/_src/h1_croaksworth.py` (uses the materials of `anchors_v2.py`).
- Redrawn from the anchor version: squat pear body, flat wide head with eye bulges, splayed toes on
  the cushion, cushion with piping folds and gold tassels.
- Hand pass: blank-stare eye (heavy lid, horizontal pupil, two-pixel wet catchlight), flat
  expressionless mouth with corner pixels, nostrils, 12 hand-placed warts (lit pixel plus shadow
  pixel) instead of height bumps (the bumps made the skin blotchy), wet sheen strokes, a smaller
  crown (24x15) with cabochons and punched dots rotated 16 degrees and lowered over the right eye,
  with a sliver of the covered eye under the band.
- Sash moved down so the throat sac under the mouth stays visible (it is the only thing that moves).
- Contact shadow removed from the symbol (it read as dashed artifacts in a reel cell).
- Renderer fix (pixellight): rim light only on the outer right edge, not on gaps between parts.

Idle (brief section 6, 6 frames at 12 fps): throat sac half-height 2.4, 3.0, 3.8, 4.4, 3.8, 3.0 px;
a glint runs across the three crown spikes on frames 2 to 5 (sizes 1, 2, 3, 1). He never blinks.
Glow mask: the glint pixels only (H1 has no light source; the brief lists glow masks for H2 to H4).

Review passes (vision, at 8x): 1) olive skin, blotchy warts, crown floating above the head, mouth
ends poking outside the body; 2) crown still high, dashed contact shadow; 3) rim light on the gap
beside the eye bulge; 4) throat pulse hidden under the sash. All fixed.
