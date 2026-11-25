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

## Phase 3: premiums H2 to H5 (Lily Crown court)

User instruction: continue with the premium phase after H1 Wise ("Ok lets continue with the H prompt"; Meshy spend approved, then "Allow meshy always no ask"). Model `nano-banana-pro` through Meshy **image-to-image** with one reference: the approved master `art/citadel/H1_wise.png`, used for rendering style, light quality and detail level only. The prompt tells the model not to copy the frog, crown, cape or frame. Seed: not exposed (`null`). 1024x1024 per take, 9 credits each, 17 takes = 153 credits (balance 740 before, 587 after). No artist, franchise or third-party artwork is named. Every take, its provider task ID, prompt and sha256: `_raw/v4/jobs.json`; review sheets were built from the raw files at full and 128 px.

Prompt order follows the citadel rules: subject and action, concrete materials, props and expression, lighting, camera, style and palette, short negatives as prose. Shared tail on every prompt: `bust portrait, head and shoulders, three-quarter view, slightly low camera angle, centered, the character fills the image edge to edge, no frame, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, noble appealing adult proportions`.

H2 take 1 used the first wording (`holding a wooden bucket of water up beside her face, the water in the bucket burning with bright orange flames`); its flames came out below the bucket, so takes 2 to 5 use the revised prompt below.

### H2: pick take 5

Flames rise out of the water inside the bucket, which is the joke; the widest proud grin of the five takes, firelight under her chin, both hands sound. Take 2 is close but its smile is smaller. Take 1 (old prompt) put the fire below the bucket.

```text
a tall elderly woman pyromancer with a proud triumphant grin holding up a wooden bucket full of water at shoulder height, the water inside the bucket is on fire, tall bright orange flames rising out of the water surface, glowing steam curling off the flames, soaking wet crimson velvet robe with gold embroidery dripping water, silver hair in a loose bun with wet strands falling free, strong noble face with laugh lines, bright firelight from the flames in the bucket lighting her face from below, warm candlelight key light from the top left, cool green rim light, wet cloth reflecting the firelight, bust portrait, head and shoulders, three-quarter view, slightly low camera angle, centered, the character fills the image edge to edge, no frame, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, noble appealing adult proportions, crimson and gold palette with emerald accents, dark navy and deep night purple background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new character and do not copy the frog, the crown, the cape or the gold frame. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra fingers, no frame, no border.
```

### H3: pick take 2

Chair eyes are the brightest secondary read at 128 px; the green eye glow tints his beard as the brief asks; the bony hand on the carved headrest is clean. Take 1 is similar with a weaker beard tint; take 4's chair eyes shrink to dots at reel size.

```text
a gaunt old necromancer with a dry knowing smirk and glowing green eyes, long flowing white beard, tattered black hooded robe with silver clasps, one bony hand resting on the carved top of an old high-backed wooden chair beside his shoulder, the chair's carved headrest has two glowing green eyes of its own, the green eye glow lighting his beard and the dark wood of the chair, cold silver moonlight rim light, dim warm candlelight key light from the top left, bust portrait, head and shoulders, three-quarter view, slightly low camera angle, centered, the character fills the image edge to edge, no frame, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, noble appealing adult proportions, black, silver and toxic green palette with gold accents, dark navy and deep night purple background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new character and do not copy the frog, the crown, the cape or the gold frame. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra fingers, no frame, no border.
```

### H4: pick take 2

Eyes closed with an open snoring mouth, a clearly lit mushroom village in the beard, nest staff and spores; the warm light shaft gives the cell depth. Take 1 has a cut-out torso edge; take 4 crops a candle into the corner.

```text
an ancient druid sound asleep and snoring with his eyes closed and mouth slightly open, an enormous long grey beard that holds a tiny village of mushroom houses with warmly lit windows, mossy green robe with bronze clasps, a gnarled wooden staff topped with a bird nest beside his shoulder, a few glowing spores floating, tiny warm window lights glowing inside the beard, soft moss texture, warm candlelight key light from the top left, cool green rim light, bust portrait, head and shoulders, three-quarter view, slightly low camera angle, centered, the character fills the image edge to edge, no frame, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, noble appealing adult proportions, moss green and bronze palette with gold accents, dark navy and deep night purple background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new character and do not copy the frog, the crown, the cape or the gold frame. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra fingers, no frame, no border.
```

### H5: pick take 2

Brave apologetic smile, rain landing on his hair and face, cable-knit cardigan over the blue robe, green rim light ties him to the court palette. Take 4 is equal on acting but its cloud is wider than the lancet top.

```text
a polite middle-aged wizard with a brave apologetic smile, cozy beige knitted cardigan over a plain blue robe, short tidy brown beard, a small grey raincloud floating just above his head and raining on him, his hair and shoulders wet, the cloud casting a soft cool shadow over his face, raindrops catching the light, warm candlelight key light from the top left, cool green rim light, bust portrait, head and shoulders, three-quarter view, slightly low camera angle, centered, the character fills the image edge to edge, no frame, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, noble appealing adult proportions, warm beige and soft blue palette with emerald and gold accents, dark navy and deep night purple background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new character and do not copy the frog, the crown, the cape or the gold frame. No cute, no baby proportions, no cartoonish, no blurry, no text, no letters, no watermark, no extra fingers, no frame, no border.
```

### Framing

`citadel/premiums/finish_premiums.py` clips each frameless pick to the H1 lancet aperture and lays a recoloured copy of `citadel/lily-frame.svg` on top: frame metal rises with value (H1 ornate gold with the crest, H2 gold, H3 silver, H4 bronze, H5 matte stone) and the corner gems take each character's colour. The first stone pass read as silver at 128 px; it was darkened to a matte warm grey. Outputs: `H{n}_<name>.png` (1024), `_256`, `_128`, `premiums_lineup_128.png` (native size, no enlargement) and `premiums_review.jpg`.

## Phase 4 sources: lows L1 to L5, Hexbook S, Hex Toad T

Same model, tool and single style reference as phase 3 (`art/citadel/H1_wise.png`, rendering style only). Seed not exposed. 20 takes at 9 credits = 180 credits (best of 3 per symbol; S has 2 because the session spend gate stopped its third request). Jobs, provider IDs and sha256: `_raw/v5/jobs.json`. Shared tail: `single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background`, plus the style-reference sentence and short negatives (no text, letters, runes, numbers, frame, people, hands). L5 asks for a spiral sigil rather than a rune so no letterform is drawn.

### L1: pick take 1

Clean plain background, cork and wax read at 128 px; take 2 has a candle in frame.

```text
a round-bellied glass flask full of glowing ruby red liquid, a cork stopper sealed with dripping red wax, tiny bubbles rising, the red inner glow refracting through the thick glass and pooling as red light under the flask, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### L2: pick take 1

Conical flask gives a silhouette distinct from the round L1; the eye bubble is legible. Take 3 is a second round flask with a candle.

```text
a tall slender glass flask of swirling glowing sapphire blue liquid, one large bubble inside shaped like a calm watching eye, caustic blue light patterns cast through the glass, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### L3: pick take 1

Square silhouette, embossed skull visible, bubbles at the neck; takes 2 and 3 add a candle or blur the skull.

```text
a square heavy glass bottle of thick bubbling glowing emerald green liquid, a small skull shape embossed in the glass, green bubbles popping at the neck, sickly green glow spilling from the liquid, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### L4: pick take 1

Horizontal scroll with the seal facing camera, the warmest seal highlight of the three.

```text
a rolled cream parchment scroll tied with a gold silk ribbon and sealed with a round red wax seal pressed with a small frog crest, warm highlight on the wax seal and gold ribbon, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### L5: pick take 2

Brightest spiral and the most legible carved bevel at 128 px.

```text
a heavy carved grey stone tablet with chiselled bevelled edges, a deep glowing cyan spiral sigil carved into its face, the cyan glow lighting the carved edges and the cracks of the stone, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### S: pick take 1

Teeth read along the cover edge and the violet flame corner is the strongest light in the set. Only two takes: the third request was stopped by the session spend gate.

```text
a thick ancient purple leather spellbook seen at three-quarter view, a row of small sharp ivory teeth along the edge of the closed cover, two silk ribbon bookmarks hanging out, an ornate gold clasp and gold corner caps, violet magical flames licking one top corner and lighting the gold, bright sparks, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

### T: pick take 3

Friendliest face, sign fully blank and level for the engine multiplier text.

```text
a small cheerful bright green toad standing upright on its hind legs, holding a blank wooden sign above its head with both front feet, the sign is a plain wooden board with nothing on it, glossy wet green skin, big friendly eyes, single object, centered, three-quarter view, slightly low camera angle, the object fills most of the image with a small even margin, warm candlelight key light from the top left, cool green rim light, glossy highlights, epic high fantasy illustration, premium slot game art, hand-painted, crisp clean edges, rich jewel-tone colors, plain solid dark navy background. Use the reference image only for its hand-painted rendering style, lighting quality and level of detail; paint a completely new subject and do not copy the frog, the crown, the cape or the gold frame. No text, no letters, no runes, no numbers, no watermark, no frame, no border, no people, no hands.
```

## Phase 5: backgrounds, G3 loading screen (art/_raw/v6)

Tool: Meshy image-to-image, nano-banana-pro, style reference `art/_raw/v3b/hall_1.png` (rendering style only). 16 takes, 144 credits; every prompt, task ID and sha256 is in `art/_raw/v6/jobs.json`, and both prompt sets are in `art/_raw/v6/prompts.json`.

- First set asked for each parallax layer on flat magenta for keying. The model ignored it (BG1c came back as a full hall with a magenta border), so the second set asks for full plates (BG1plate, BG2plate) that are split into layers b and c in code, skies as separate full frames, and isolated elements (BG1d cauldron on balustrade, BG1e candle and banner, BG2d lily pads, BG2e reeds) with background removal.
- Shared tail: hand-painted epic fantasy environment, emerald and gold with deep night purple, darker and less saturated than the symbols, no characters, people, animals, text, letters, runes, watermark, frame or border.
- Known take defects handled in code: BG1e right side erased by the remover (left element mirrored with variation); BG2e has candles at the reed base (cropped).
- Brief deviation: BG1d asks for the judges table and cauldrons; the take is a cauldron on a balustrade segment, no table.

## Phase 6: UI kit sources (art/_raw/v7)

Tool: Meshy image-to-image, nano-banana-pro, style reference `art/citadel/H1_wise.png` (rendering style and materials only). 6 takes generated (F1, U1, U2, P1, M1, W1), about 60 credits; prompts, IDs and sha256 in `art/_raw/v7/jobs.json`, all 14 planned prompts in `art/_raw/v7/prompts.json`.

- Shared tail: premium hand-painted fantasy slot UI asset, emerald and gold with deep night purple, no people, text, letters, numbers, runes or watermark.
- Not generated: the four W1 icons, B1, B2, G1 and G2. The Hermes per-chat Meshy spend limit (200 credits) blocked them; they are listed under `blocked_by_spend_limit`.
- W1: background removal wrongly erased three of the four enamel fields; they are rebuilt in code. The fireball, swirl and smoke icons are code placeholders; the toad icon is cut from `T_hex_toad.png`.

## Phase 8 provenance addendum

The entries above preserve the history of each batch. The ledger below records the final picks and supersedes interim notes about missing takes. Credits are the sums of `consumed_credits` in the local job records, not account charges verified with Meshy. Prompts, parameters, credited usage and task IDs are in the cited records; a null seed means the provider did not return it.

### v3b: Citadel casting and environment auditions

Meshy, `nano-banana-pro`; original casting and scene generations without external image references. `art/_raw/v3b/jobs.json` has 17 takes and 153 credits. H1 alternatives picked for the audition: `H1_stoic_1.png`, `H1_wise_2.png`, `H1_imperious_4.png`; final H1 is `H1_wise_2.png`. The finish logs the common frame, keyed alpha and registered isolation work above; `hall_1.png` went on to be the style reference for v6, not the final BG1 plate.

### v4 and v5: Court, low symbols and specials

Meshy image-to-image, `nano-banana-pro`, reference `art/citadel/H1_wise.png`. v4: `art/_raw/v4/jobs.json` and `prompts.json`, 17 takes, 153 credits; H2/H3/H4/H5 picks 5/2/2/2. v5: `art/_raw/v5/jobs.json` and `prompts.json`, 20 takes, 180 credits; L1/L2/L3/L4/L5/S/T picks 1/1/1/1/2/1/3. The code refinements above and in `citadel/symbols/SYMBOLS_QA.md` cover the key, support clearances, glass/reflection cleanup, restrained glow and text-free T sign; S was subsequently promoted with a violet/teal crown behind the silhouette.

### v6 follow-up: Coherent Citadel hall and final landscape picks

Meshy image-to-image, `nano-banana-pro`, style reference `art/_raw/v3b/hall_1.png`. `art/_raw/v6/jobs.json` adds `BG1table_L.png`, `BG1coherent_L.png` and `BG1coherent_P.png` at 9 credits each, 27 additional credits (19 takes, 171 credits total). `art/_raw/v6/prompts_coherent.txt` and the final job prompts document the single-camera correction. Picks are the two `BG1coherent_*` takes for all BG1 planes; `BG1table_L` is not a production plate. BG1d is now the table/cauldron region cut from the coherent view, not the earlier isolated balustrade. BG2 uses `BG2a_L/P` for sky, `BG2plate_L/P` for tower/tree planes, `BG2d_L` for lily pads, `BG2e_P` for reeds, and `BG2red_L/P` for stage 3. G3 uses `G3_L/P`. `backgrounds/build_backgrounds.py` and `backgrounds/build_2x.py` apply masks, occlusion fills, dark center grading, glow and parity between orientations; the 2x plates use local Real-ESRGAN `realesrgan-x4plus`, not a further Meshy batch.

### v7 batch 2: Buy cards, emblem, big win and painted wheel icons

Meshy image-to-image, `nano-banana-pro`, reference `art/citadel/H1_wise.png`. `art/_raw/v7/jobs.json` and `prompts.json` are the prompt records. First batch: six takes, 60 credits. Second batch: seven selected takes, 63 credits (`B1.png`, `B2.png`, `G1.png`, `G2.png`, `W1i_fire.png`, `W1i_swirl.png`, `W1i_smoke.png`). v7 total: 13 takes, 123 credits. The three painted wheel icons supersede the placeholders; the toad is still cut from the v5 T pick. `ui/phase6_painted.py` and `ui/UI_QA.md` record alpha cleanup, shared painted frame adaptation, B2 sky blend, the four G2 tier grades including the revised full-spectrum rainbow, and layered additive emission. G1 is text-free; the approved stacked wordmark is a separate, code-built asset. M1 frame adapts U1 and the charged/empty pips use the M1 pick; P1/U1/U2/F1 continue to use their first-batch picks.

### v8: Premium hidden-area plates

Meshy image-to-image, `nano-banana-pro`; exact references and prompts in `art/_raw/v8/jobs.json`. Five 9-credit jobs, 45 credits. All five `H1_behind.png` through `H5_behind.png` are selected to supply occluded material. H1 uses `art/citadel/H1_wise.png`; H2-H5 use the v4 picks in the order above. The edits remove occluding moving parts while asking to leave the approved pose and camera unchanged. `citadel/premiums/hidden_plate_h1.py` and `hidden_plates.py` register, blend and confine the regenerated pixels to the reveal regions; the originals remain the visible rest pose. See each production folder's `_hidden_plate_meta.json` and `BUILD_RIG_QA.md`, including H1 in `citadel/wise-production/`. This is generated material with code compositing, not manual paint-over.

### Procedural assets (no generator job, no provider credits)

- `AMB1` dust, `AMB2` fireflies, `AMB3` candle flame, `AMB4` additive shafts, `AMB5` tiled fog, `AMB6` stage-3 toad rain: `backgrounds/build_backgrounds.py`, with deterministic seed and playback settings in `ambient/ambient.json`. The shipped picks are those native sheets; fireflies/flame have separate emission and shafts are additive by design.
- `X1` fireball, `X2` transmute wave, `X3` smoke ring, `X4` lightning, `X5` splash, `X6` sparkle burst and `particles` (sparks, embers, droplets, stars): `vfx/build_vfx.py`, original code with project palette and no external generator image reference. The shipped picks are the final atlas color/additive pairs and native particles; see `vfx/VFX_QA.md` and per-effect JSON for the deterministic build and handoff. No human paint-over is claimed.
