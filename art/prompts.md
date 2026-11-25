# Prompt log (brief v3)

Brief v3 replaces every earlier look: premium stylized 2D slot art, no pixel art, no horror style.
All earlier art and logs are in `art/_archive/` (untouched) and are not used as a style reference.

## Generator status (updated)

Checkpoint 1 was generated with **Meshy text-to-image, model nano-banana-pro** (user's pick), after
the user added a Meshy API key: 20 generations, 9 credits each, 180 credits (balance 1100 to 920, checked); the s250 test image is the SF-A H1 image. One
result per prompt (Meshy returns one image per task, so there is no best-of-4 pick). Task IDs per
file: `art/_raw/meshy_tasks.json`. Differences from the Midjourney plan below: no `--stylize` and no
`--no`; the negatives are written into the prompt as "No pixel art, no photo, ...", and the
parameter test uses wording instead of `--stylize` (see that section). Check Meshy's terms for
commercial use on the user's plan before shipping (not verified here). Paint-over and real hand
edits (brief section 7) start in phase 2; nothing in `_raw/` has been edited.

Original note: I cannot run Midjourney myself. Brief section 0: "write the prompts, give them to the user, and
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

**H1, King Croakus the Unblinking**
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

**S, Hexbook scatter**
```
premium slot game scatter symbol, a thick ancient purple leather spellbook with small sharp teeth along the cover edge, ribbon bookmarks, a gold clasp and gold corners, magical flames licking one corner, sparks, the flames light the gold, warm key light from the top left, magenta rim light, the most special and glowing symbol on the board, [STYLE], single object, centered, plain solid dark navy background --ar 1:1 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

**BG, base background crop**
```
premium slot game background, the grand contest hall of a wizard tower at night, tall arched windows with a starry sky, stone arches, hanging crimson and indigo banners, bookshelves, floating candles casting warm light, darker, calmer and less saturated toward the center where the reels go, warm candlelight key from the top left, cool moonlight from the windows, [STYLE], no characters, layered depth, darker toward the center --ar 16:9 --stylize 250 --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

## Parameter test (brief section 3)

Done on direction A with Meshy, which has no `--stylize`; the three levels were written into the
prompt: s100 = "restrained stylization that stays close to the description, simpler shapes and
calmer lighting"; s250 = the standard prompt (same image as SF-A H1); s500 = "very highly stylized
bold artistic interpretation, dramatic exaggerated shapes, theatrical lighting and rich ornamental
flourishes". Result: s100 lost the crown slipping over the eye; s250 has every brief detail; s500
drifted toward a more realistic render with a thinner frame. Recommendation: s250. Files:
`art/_raw/param_test/`, sheet `art/_anchor/param_test_H1.png`.

Original plan:

Run on the strongest direction (A unless the frames say otherwise): the H1 prompt above with that
direction's block, three times, changing only `--stylize`: `100`, `250`, `500`. The user's pick is
locked here for the rest of the project.

## Style frame assembly (after the images come back)

`art/_src/style_frame.py`: keys out the navy background, places H1 large next to a 3x3 board mock
(128 px cells, the 1x symbol size) on the background crop darkened toward the centre, and writes
`art/_anchor/SF-A.png` (1920x1080) plus a phone-size preview and a side-by-side sheet of all three.
Paint-over edits are logged here per asset.

## Checkpoint 1 results

Assembled with `art/_src/style_frame.py`: `art/_anchor/SF-A.png`, `SF-B.png`, `SF-C.png` (1920x1080),
`SF-*_phone.png` (640x360), `SF_side_by_side.png`, `SF_phone_side_by_side.png`, raw symbol contact
sheet `raw_symbols_contact.png`. Assembler changes after review: the board moved to the screen
center (brief 12.5: the reels own the center), the dark vignette follows it, and background removal
now only clears navy connected to the image border (flood fill), so blue rim light inside a symbol
stays opaque.

Review notes (vision, full size and phone size):
- **SF-A painterly:** richest and most premium; H1 has every brief detail (crown over one eye, blank
  stare, sash and lion medal, ornate gold frame with gems). L1 has a light beam in its background;
  the background banner shows letter-like marks (would be painted out).
- **SF-B stylized 3D:** clean and readable, but H1's eyes read closed and the crown sits on top; the
  hexbook shows no teeth.
- **SF-C cel-shaded:** punchy and very readable at phone size, but the rune stone is a plain letter
  R (counts as text), the background banners carry letter-like runes, and the hexbook teeth are
  not visible.

## Phase 2: H1 King Croakus the Unblinking (direction C, s250)

Approval: user chose direction C ("Go with c"); parameter not named, s250 used (see
`art/_anchor/approved_direction.md`).

Generation (Meshy nano-banana-pro, 4 candidates, best of 4): v1 = SF-C H1; v2, v3, v4 new prompts
that push the crown fully over one eye, the deadpan stare and "No letters, no runes, no symbols"
(27 credits). Task IDs in `art/_raw/meshy_tasks.json`, files `art/_raw/H1/`. **Pick: v4** (round
ornate gold frame with green gems, crown slid over his right eye, open eye blank with a small pupil,
sash and medal, clean outlines). v4 prompt:

```
premium slot game symbol, an ordinary fat brown toad who is the king, sitting stiff and dignified, glossy warty skin with a wet sheen, a heavy gold crown far too big for him tilted down over his left eye, his right eye wide open, perfectly blank and unblinking with a tiny pupil, a red velvet official sash with a gold medal, framed on an ornate gold backplate with carved filigree and two small green gems, warm key light from the top left, cool blue rim light, sharp highlight on the crown, bold graphic cel-shaded illustration, clean confident linework, two-tone shading with crisp shadow shapes, punchy saturated colors, strong rim light, crisp clean edges, bust portrait, head and shoulders, three-quarter view, centered, plain solid dark navy background. No letters, no runes, no symbols, no pixel art, no photo, no blur, no muddy colors, no text, no watermark, no logo, no baby proportions, no gore, no horror.
```

Paint-over (`art/_src/h1_pipeline.py`, all edits in code, logged here): clean cutout (navy removed
only where connected to the border); saturation +10 percent and contrast +6 percent so brown and
gold separate from the background and the other symbols; unsharp mask for crisp edges; the pupil
painted out and repainted smaller (radius 9 to 7 px at 1024) and slightly off-centre with a new
catchlight, for the blank stare; painted eyelids (half and closed: skin tones sampled around the
eye, cel shadow band, lit stripe, 13 px ink edge, crease, wet highlight) after the first version
read as a pasted disc; painted crown glint; glow layer from the crown's hottest gold and the gems.
Not done by a human: the brief notes that purely AI-generated images are not copyrightable in the
US; these code edits are real changes, but a human artist's paint-over is still recommended before
release.

Animations: idle 3 s (still, one glint pass), max win 3 s (slow blink, hold, gold explosion). The
first explosion drew coins over the face; rebuilt so rays and coins sit behind the symbol and only
sparkles outside the frame are in front. Rig plan: `art/spine/H1_croakus/RIG_PLAN.md`.

## Citadel revision: the Lily Crown (casting, not approval)

The Frog King rules an emerald wizard citadel. The humor is his refusal to react, not a comic rendering style. Three auditions, one common gold lancet with reeds and an enamel frog seal. The previous brown king and SF-C frame are retained as history, not style references. Casting decision: the user selected 02 / Wise. The finished master `art/citadel/H1_wise.png` is the style and Edit Model reference. No new provider job or reference ID was created for this selection. H2 remains on hold.

### Generator record and casting decision

Retrieved existing, completed Meshy jobs rather than buying duplicates. Model: `nano-banana-pro`; one image per task, no external art references. The original prompts below are verbatim rather than reconstructed. The provider did not return a seed: `null` means **not exposed**, not zero. `--stylize`, `--sref` and `--no` are not API parameters on this model. The existing jobs used negative prose and placed camera before lighting; these are not represented as new, rule-compliant runs. For future requests: subject/action; concrete materials, props and expression; lighting; camera; style and palette; short `--no` in the prompt log and its prose equivalent for this provider. Lock the chosen image as both style and edit reference only after the user's pick.

`_raw/v3b/jobs.json` binds the exact prompt, model, seed availability, dimensions and provider ID to each source PNG. `citadel/H1_audition.jpg` displays all four candidates for each expression in job order.

**Stoic: take 1/4** (`01a21108-10c4-7196-9d91-1e474dbaa2c8`, 1024x1024). Straight, wide-set eyes and a level mouth keep the gag legible at 128 px. The upright scepter and one hand resting over the sill make him look composed rather than vacant.

```text
regal emerald-green frog king sitting perfectly upright and still, stoic, a calm unblinking royal stare straight ahead, handsome noble frog face, heavy gold crown set with green gems, ermine-trimmed deep purple royal velvet cape, gold scepter held upright, framed by an ornate gothic gold frame with a pointed arch top, gold leaf filigree, a small green and gold frog crest at the top and emerald gems at the corners, bust portrait, three-quarter view, low camera angle for grandeur, warm candlelight key light from the top left, cool green rim light, soft god rays, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, emerald and gold palette with deep night purple accents, plain solid dark navy background. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra limbs.
```

**Wise: take 2/4** (`01a21108-91ff-719a-bc68-8e1340a6688a`, 1024x1024). Heavy lids, a broad throat, a gold chain and stacked hands make his patience visible. Better facial contrast and a larger head than candidate 3. The scepter is intentionally subordinate.

```text
regal emerald-green frog king resting one webbed hand on a gold scepter, wise, heavy-lidded calm unblinking royal stare, an old and noble frog face with a dignified throat pouch, heavy gold crown set with green gems, ermine-trimmed deep purple royal velvet cape, a gold chain of office, framed by an ornate gothic gold frame with a pointed arch top, gold leaf filigree, a small green and gold frog crest at the top and emerald gems at the corners, bust portrait, three-quarter view, low camera angle for grandeur, warm candlelight key light from the top left, cool green rim light, soft god rays, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, emerald and gold palette with deep night purple accents, plain solid dark navy background. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra limbs.
```

**Imperious: take 4/4** (`01a2110b-bab0-7662-9937-922064061ad0`, 1024x1024). A lifted chin and foreshortened scepter cross the frame on one diagonal. He gives an order without changing his expression; the fingers and open eyes still separate at reel size.

```text
regal emerald-green frog king with his chin raised high, imperious, looking down his nose with a calm unblinking royal stare, handsome proud frog face, gold scepter pointed forward in command, heavy gold crown set with green gems, ermine-trimmed deep purple royal velvet cape, framed by an ornate gothic gold frame with a pointed arch top, gold leaf filigree, a small green and gold frog crest at the top and emerald gems at the corners, bust portrait, three-quarter view, low camera angle for grandeur, warm candlelight key light from the top left, cool green rim light, soft god rays, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, emerald and gold palette with deep night purple accents, plain solid dark navy background. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra limbs.
```

### Artwork and registration

`citadel/finish_h1.py` registers the selects behind the same pointed arch. `citadel/lily-frame.svg` and `citadel/crest.svg` are original vector drawings, not image generations. The crest combines two raised frog eyes, a three-pronged crown, the split lily pad and two reeds. It also works as a standalone silhouette on a wax seal. Each 1024 px RGBA master is reduced directly to its own 128 px RGBA file; the review sheet includes both presentation and native-size views.

The historical environment pool contains two painted hall plates, two gate plates and one throne study, not four of each. They are supporting layers, not extra H1 candidates. Screen layouts, typography, controls, parchment and heraldic geometry are built in code rather than claimed as model output. No seed or additional generated candidates have been invented.

## Citadel motion overhaul: same artwork

No image-generation prompt, seed, model call or new character design. Source plates are the captured Citadel board, heraldry and props from baseline `44fd582`; the premium reference is the selected Wise portrait, registered eyelids and the original max-win clip in `citadel/wise-production/` (`746f7be`). The new direction changes timing, pose deformation, camera, light and particles. A missing historical animation is a static baseline, not an invented before clip. Motion review sources and exports live in `spine/citadel-motion/`; this is a preview, not a change to payouts or an authorization to paint H2.

## Rename pass: Croakmancer

Names only; no character art redrawn and no generator calls. Name map and the full list of renamed files and notes: `art/branding/NAMES.md`. Verbatim prompts above are left exactly as submitted.

### Wordmark directions (no image generator)

Lettering is the only drawn text in the art set. Set in code from SIL Open Font License fonts (`art/branding/fonts/`, licenses included) and rendered with resvg: `art/branding/wordmark/build_wordmarks.mjs` (SVG sources in `wordmark/out/`), presentation by `present_wordmarks.py`. Every option is built around the approved Lily Crown crest (`art/citadel/crest.png`): gold leaf letter fill, ink keyline, emerald enamel border, soft drop shadow, so the same art reads on dark and light grounds.
- **A, Royal Capitals:** Cinzel Decorative Black on a gentle arch under the crest, gilded rule with an emerald diamond. Most regal; the thin decorative serifs are the weakest at small size.
- **B, Gothic Charter:** Pirata One blackletter in mixed case, crest set in an emerald and gold seal at the left, gilded rule. Horizontal lockup; strongest medieval voice, readable at small size because of the mixed case and heavy weight.
- **C, Carved Banner:** Uncial Antiqua capitals on an emerald ribbon with gold edges; the crest sits on the ribbon's top edge. Most compact for lobby tiles.
- **Text-free emblem:** crest over crossed gold wands with an empty emerald ribbon (`CROAKMANCER_emblem_textfree_512.png`, brief asset G1).
Lobby tiles (300x300) compose the approved Wise portrait on the hall plate with each wordmark. The tile size is a review size; the platform's thumbnail spec has not been checked.

### Motion overhaul result

No generator calls. Everything below is timing code over approved art; the full frame-by-frame sheet is `art/spine/citadel-motion/TIMING_SHEET.md`.
- Runtime scenes (60 fps): `reels.js` (reel spin, symbol land, Hexbook tease and land, Hex Wheel, Fireball, Toad Storm, Transmute, Dud) and `payoffs.js` (King Croakus max win, winning line, candle, Backfire stage up, Hex Hour trigger, big win tiers), played by `review.html` through `motion-core.js` (Turbo, reduced motion, tap-to-skip over 2 s, win > bet gate, 64-sprite particle pool).
- After the first agent pass, review of the rendered frames found the reels, Fireball and Hex Wheel still too safe and three rule breaks; fixed before commit: reel motion blur (stretch, ghosts, streaks), a new Fireball (charge, smear launch, 3-frame hit-stop, flash, rings, 10 px shake, lows burn and refill), Hex Wheel smear, tension glow, pop and spell burst, Hexbook darkening, auras, rattle and board-wide shockwave, banner jolt and punch-scale on tier upgrades, count-up punch on wins, Hex Hour white flash and camera swoop. The King was moving in Toad Storm, Dud and the winning line, which breaks "he stays perfectly still"; those now use the crest frog (Hex Toad stand-in), a deflating spell orb and a red potion line.
- Spine (`rig/`): `H1_wise.json` bound to the registered Wise PSD layers (atlas `images.atlas` + `images/images.png`), H2 to H5 bone-only clips marked UNBOUND until their art exists. Validated with the official spine-core 4.2 runtime; no `.spine` project because no Spine editor is installed here.
- Videos (`comparisons/`, 1968x656, 60 fps, procedural audio): reel spin and land, King max win, Hexbook anticipation and land, Hex Wheel, Fireball, stage up (Toadpocalypse), big win tier upgrade. Before = the real previous state: the board's instant Cast swap, the previous Wise max-win clip, or a labeled static baseline where no animation existed.
