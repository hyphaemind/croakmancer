# Prompt log

Method: no image generator is used. Toadally Miscast art is painted in code with the `pixel-art-8bit`
skill (`hyphaemind/slot-studio/skills/pixel-art-8bit`, toolkit `pixelkit.py`): primitives for the
silhouettes, top-left shading, hand-typed pixel rows for faces and props, then a 1 px outline. Every
pixel is authored, so there is no `_raw` generator output and no generator licence to track. The
"prompt" for each asset is its source function, listed below with what was hand-edited.

## A00 Style anchor (phase 1)

- Source: `art/_src/characters.py` functions `H1` to `H5` and `anchor()`; 320x180 native, shown at 3x.
- Content: Gerald (H5), Grimsby and his chair (H3), Archmage Croaksworth on a raised step (H1),
  Ignatia Soot (H2) and Old Mossbeard (H4) lined up in the contest hall: stone wall, arched night
  window with moon, red and indigo banners, six floating candles, stone floor with contact shadows.
- Colors: painted with roles (`IDEAL` in the source) and mapped automatically to each candidate
  palette for the comparison. After the palette is locked every role is assigned by hand.
- Review passes (vision review at 8x after each):
  1. First draft of all five characters.
  2. H2: smaller bun with strands, wider flared robe, hanging left sleeve, larger bucket and flame.
     H3: the reaching hand redrawn as bony fingers. H4: beard redrawn with three wavy tips, strands,
     visible closed eyes, brows and moustache; mushroom houses respaced. H5: raincloud moved over the
     right shoe with rain and a splash, wet shoe pixel.
  3. H2: steam redrawn as larger lit puffs (small puffs read as sparkles). Anchor: window sill and
     dithered contact shadows under every character.
- Candidate palettes (Lospec): `endesga-32`, `dawnbringer-32`, `resurrect-32` (`art/_anchor/*.hex`).
