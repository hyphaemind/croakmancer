# Prompt log (brief v3)

Brief v3 replaces every earlier look: premium stylized 2D slot art, no pixel art, no horror style.
All earlier art and logs are in `art/_archive/` (untouched) and are not used as a style reference.

## Generator status

I cannot run Midjourney myself. Brief section 0: "write the prompts, give them to the user, and
continue from the images they send back". The other generators reachable from this machine were
checked and not used: the Meshy MCP has no API key configured, and the free Pollinations tier is
non-commercial only, which does not fit a commercial slot. So phase 1 is: the prompts below, run
by the user in Midjourney V8.2, then I composite the style frames from the returned images
(`art/_src/style_frame.py`), paint over and log what was edited.

Where to put the results: `art/_raw/SF-A/`, `art/_raw/SF-B/`, `art/_raw/SF-C/`, file names
`H1.png`, `L1.png`, `L2.png`, `L5.png`, `S.png`, `BG.png` (best of 4 for each, untouched), and the
parameter test as `art/_raw/param_test/H1_s100.png`, `H1_s250.png`, `H1_s500.png`. Note the job ID
or seed of each pick so it can be logged.

Phase 1 prompts have no `--sref` (there is no anchor yet; the approved style frame becomes
ANCHOR_URL from phase 2 on).

## Checkpoint 1: style frames

Shared ending for every prompt in this section:
`--stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror`
Symbols use `--ar 1:1`, the background uses `--ar 16:9`.

Style blocks (brief section 3):
- **A, Painterly fantasy (recommended):** `premium fantasy slot game art, stylized hand-painted 2D illustration, high-end animated feature character design, bold readable shapes, appealing exaggerated proportions, rich cinematic lighting, warm key light from the top left, colored rim light, jewel-tone colors, polished painterly texture, crisp clean edges`
- **B, Stylized 3D look:** `stylized 3D animated feature film render, soft subsurface skin, clay-like materials, cinematic lighting, colored rim light, rich saturated colors, crisp clean silhouette`
- **C, Bold cel-shaded:** `bold graphic cel-shaded illustration, clean confident linework, two-tone shading with crisp shadow shapes, punchy saturated colors, strong rim light, crisp clean edges`

Replace `[STYLE]` with the block of the direction. Six prompts per direction, 18 in total.

**H1, Archmage Croaksworth**
```
premium slot game symbol, a fat dignified brown toad with glossy warty skin and a completely blank stare, a heavy gold crown slipping over one eye, a red velvet sash with a gold medal, sitting very upright like a king, framed on an ornate gold backplate with carved filigree, warm key light from the top left, cool blue rim light, a sharp highlight on the crown, wet sheen on the skin, [STYLE], bust portrait, head and shoulders, three-quarter view, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**L1, Red potion**
```
premium slot game symbol, a round glass flask of glowing red liquid with a cork and a dark red wax seal, light refracting through the glass, the liquid glows from inside, warm key light from the top left, colored rim light, [STYLE], single object, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**L2, Blue potion**
```
premium slot game symbol, a tall glass flask of swirling glowing blue liquid with one bubble shaped like an eye, inner glow, caustic light on the base, warm key light from the top left, colored rim light, [STYLE], single object, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**L5, Rune stone**
```
premium slot game symbol, a heavy carved grey stone with one deep glowing cyan rune, the rune glow lighting the carved edges, warm key light from the top left, cyan rim light, [STYLE], single object, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**S, Spellbook scatter**
```
premium slot game scatter symbol, a thick ancient purple leather spellbook with small sharp teeth along the cover edge, ribbon bookmarks, a gold clasp and gold corners, magical flames licking one corner, sparks, the flames light the gold, warm key light from the top left, magenta rim light, the most special and glowing symbol on the board, [STYLE], single object, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**BG, base background crop**
```
premium slot game background, the grand contest hall of a wizard tower at night, tall arched windows with a starry sky, stone arches, hanging crimson and indigo banners, bookshelves, floating candles casting warm light, darker, calmer and less saturated toward the center where the reels go, warm candlelight key from the top left, cool moonlight from the windows, [STYLE], no characters, layered depth, darker toward the center --ar 16:9 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

## Parameter test (brief section 3)

Run on the strongest direction (A unless the frames say otherwise): the H1 prompt above with that
direction's block, three times, changing only `--stylize`: `100`, `250`, `500`. The user's pick is
locked here for the rest of the project.

## Style frame assembly (after the images come back)

`art/_src/style_frame.py`: keys out the navy background, places H1 large next to a 3x3 board mock
(128 px cells, the 1x symbol size) on the background crop darkened toward the centre, and writes
`art/_anchor/SF-A.png` (1920x1080) plus a phone-size preview and a side-by-side sheet of all three.
Paint-over edits are logged here per asset.
