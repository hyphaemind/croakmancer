# Art brief v2: Toadally Miscast (high-detail pixel art wizard slot)

You are the art agent for a slot game called Toadally Miscast. Your job is to produce every visual asset listed in section 5 as premium, immersive, high-detail pixel art, organized as in section 8, with a prompt log. Never use em dashes in anything you write.

## How this brief is used

- This file is the master brief, version 2. Keep it loaded as your reference for the whole project. It is never repeated in later messages.
- **v2 replaces the v1 look.** v1 asked for flat NES-style art at 40x40. That is no longer the target. Move all v1 art into `art/_v1_archive/` (never delete it; it stays in git) and use it only as a reference for character ideas.
- The work runs in 9 phases, 0 to 8 (section 11). Phase 0 sets up the private repos (section 0b); skip it if it is already done. The user sends one short phase prompt at a time. Do only that phase, then stop and wait.
- Between phases the user sends feedback (for example "H3's chair needs bigger eyes"). Apply it to the named assets before starting the next phase, and log the change in prompts.md.
- Never start a phase on your own, never merge phases, and never redo an approved asset unless the user asks.
- At the start of every phase, reread sections 2, 2b, 3 and 9 so the rules stay fresh.
- Sections 0 to 11 are your instructions. Section 12 is the full game design (bonus, screen layout, effects, base template, math, compliance) so your art fits how the game plays. It is context, not extra tasks.
- The `diagrams/` folder next to this file holds `bonus_flow.png`, `screen_layout.png` and `base_template.png`. Each is also described in text in section 12.

## 0. Load your skills first (mandatory)

1. List every skill available to you.
2. Load every skill that relates to any of these: image generation, Midjourney or prompt writing, pixel art, image editing, upscaling or downscaling, background removal, sprite sheets or animation, lighting or normal maps, palettes, file conversion, image QA.
3. If a skill named `pixel-slot-art-prompts` exists, use it for prompt technique (structure, references, consistency). **Its style block and sizes are from v1 and are overridden by this brief.**
4. For every later step, check whether a loaded skill covers it and use that skill instead of improvising.
5. Priority when things conflict: this brief wins on style, sizes, asset list, file names and content rules; a skill wins only on technique.

If you cannot run Midjourney (or another image generator) yourself, write the prompts, give them to the user, and continue from the images they send back.

## 0b. Save everything to private repos on the hyphaemind org (before any art)

1. **Check access.** Confirm you can create repos in the `hyphaemind` GitHub org (for example with `gh`). If you cannot, stop and tell the user.
2. **Inventory.** List every slot-related repo, folder and file you can see: the existing slot engine and base template, math, frontend, docs, briefs, art. Show the list to the user.
3. **Create these repos, all private:**

| Repo | Holds |
| --- | --- |
| `hyphaemind/toadally-miscast` | This game: `docs/` (this brief, `diagrams/`, concept doc exports), `art/` (section 8), `math/`, `frontend/` |
| `hyphaemind/slot-template` | The shared base template every slot plugs into (section 12.7) |
| `hyphaemind/slot-studio` | Cross-game material: skills such as `pixel-slot-art-prompts`, briefs, design system notes, an index of all slot repos |

4. **Verify private.** After creating each repo, check its visibility (for example `gh repo view hyphaemind/<name> --json visibility`). It must say PRIVATE. If any repo is public, stop and tell the user immediately.
5. **Existing work.** Never delete, rename, transfer or change the visibility of an existing repo. If the user's existing engine or template repo lives outside the org, ask before importing it (keeping its git history) into `slot-template`. If a repo with one of the names above already exists, do not overwrite it; ask.
6. **Large files.** Use Git LFS for images and art sources (`*.png`, `*.psd`, `*.aseprite`, `*.gif`, `*.wav`, `*.ogg`). If LFS is unavailable, ask before committing art.
7. **Secrets.** Add a `.gitignore` that excludes `.env`, API keys, tokens and credentials. Never commit Midjourney, GitHub or any other credentials.
8. **Commit as you go.** Commit and push at the end of every phase with a message like `Phase 3: premiums H2 to H5`.

## 1. The game in one paragraph

Pixeldorf is a kingdom inside a cursed game cartridge, ruled for 43 years by Archmage Croaksworth, who turned out to be an ordinary toad. Every spell now accidentally makes toads. In the bonus, a spell wheel casts Fireball, Polymorph, Toad Rain or Fizzle each spin; Toads carry multipliers; dead spins bank Toads in the Pond and charge a 3-stage Miscast Meter that grows the board from 6x5 to 6x7. Tone: deadpan absurd comedy inside a world that looks rich, atmospheric and worth getting lost in.

## 2. Art direction (non-negotiable)

The target is modern high-detail pixel art: the craft of the best 16-bit and 32-bit era games pushed further with cinematic lighting, depth and constant ambient life. Stylized, not photoreal: realism comes from light, materials and believable proportions, while every pixel stays crisp and hand-placed.

| Rule | Value |
| --- | --- |
| Native canvas | 960x540 pixels, shown at exactly 2x (1920x1080) |
| Symbol cell | 64x64 native pixels. Premiums fill up to 64x64. Lows are 52x52 art centered in the cell |
| Board | 6x5 base (384x320 native), grows to 6x7 (384x448) in the bonus |
| Palette | One 64-color master palette built as hue-shifted ramps (shadows lean cool, highlights lean warm). Every pixel is a palette color |
| Shading | 3 to 5 step ramps per material, hue-shifted, readable form; dithering only for texture and soft transitions, used sparingly |
| Outlines | Selective outlines: a darker tone of the local color, lighter where light hits, never a uniform pure black line. No outlines on backgrounds |
| Anti-aliasing | Hand-placed selective anti-aliasing on curves is allowed. No blur, no soft brushes, no automatic smoothing |
| Lighting | Every scene has a warm key light from the top left plus a colored rim light (base: candlelight key, cool moonlight rim; bonus: moonlight key, green spell-glow rim) |
| Glow | Light sources are painted bright in the sprite AND exported as a separate `_glow.png` mask the engine adds as bloom |
| Materials | Wet cloth, wood grain, stone, slime, flame, metal and glass must each read as their material |
| Proportions | Believable adult proportions, 3/4 view, expressive faces. No chibi, no big-head cute style |
| Depth | Backgrounds in 5 parallax layers plus separate particle and light-shaft layers |
| Animation | Idle loops 6 to 8 frames, win loops 10 to 16 frames, ambient loops 8 to 12 frames, all at 12 fps |
| Text | Never inside images. All words and numbers are added by the game engine |

## 2b. What "better" means (the quality bar)

Make it look like this:

- **Light tells the story.** Every asset has a clear light source, cast shadows on the ground plane, rim light separating characters from the background, and glowing elements that actually light their surroundings (Ignatia's burning bucket lights her face from below; Grimsby's eyes tint the chair green).
- **Depth and atmosphere.** Haze in far layers, darker and more saturated near layers, a foreground layer framing the reels, light shafts and floating dust or fireflies in front of the background.
- **The world is alive.** Candles flicker, banners sway, fog drifts, fireflies wander, the pond ripples, mushroom-town windows blink. Nothing on screen is fully static except Croaksworth, which is the joke.
- **Characters act.** Strong poses with weight, readable expressions, secondary motion (beards, robes, steam, smoke).
- **Readable at a glance.** At 1x on a phone, every symbol is recognized by silhouette and main color in under a second.
- **Cohesion.** All assets share the palette, light direction and level of detail. Nothing looks pasted in.

Avoid:

- Flat lighting, pillow shading (shading from the edges inward), uniform black outlines.
- Banding (parallel same-width color stripes), jaggies, orphan pixels, noisy dithering.
- Mixed pixel sizes, scaled-up pixels inside a 1x image, blurry edges.
- AI mush: melted hands, extra fingers, nonsense ornaments, details that dissolve on close look.
- Stiff symmetric front-on poses, empty backgrounds, muddy dark midtones.

## 3. Prompt rules

Prompt order, always:

1. Asset phrase, for example `detailed pixel art slot game symbol`.
2. Subject with concrete visual details: pose, expression, clothing, props, materials (section 4).
3. Light: key light, rim light, any glowing element and what it lights.
4. Style block (below).
5. Framing: `three-quarter view, centered, full body` for symbols; `no characters, layered depth` for backgrounds.
6. Background: `plain solid dark navy background` for anything that needs a cutout.
7. Parameters last.

Style block:

```
high-detail modern pixel art, 16-bit and 32-bit era craft, hand-placed pixels, hue-shifted shading with rich color ramps, selective colored outlines, dramatic cinematic lighting, warm key light from the top left, cool rim light, atmospheric, crisp square pixels, readable silhouette
```

Shared Midjourney suffix (V8.2 is the current default):

```
--stylize 150 --sref ANCHOR_URL --no blur, soft focus, brush strokes, 3d render, photo, text, watermark, smooth gradients, chibi, cute
```

In phase 1 also test `--raw --stylize 50` against `--stylize 150` and `--stylize 300` on the same prompt, and keep whichever the user prefers for the rest of the project. Record the choice in prompts.md.

Generate at the largest size available (HD if offered), then downscale to native size (section 7). More source pixels per final pixel gives cleaner results.

Character consistency on V8: use the Edit Model with up to 4 reference images of the approved symbol. `--oref` works only on V7. `--cref` is not supported on V7 or V8. Seeds give near matches, not exact ones. Check docs.midjourney.com if a parameter's support is in doubt.

Other generators: keep the same prompt text, map aspect ratio, negative prompt, style reference and seed to that tool's fields, and drop anything it lacks.

Content rules (hard):

- Every character reads clearly as an adult. Never chibi or child-like (Stake Engine rejects this).
- No franchise names, existing characters, game titles, console brands or living artists in prompts.
- No Stake or Kick branding.
- Nothing explicit, gory or in poor taste.

## 4. Characters and symbols

| ID | Name | Main color | Subject for prompts | Light and material notes |
| --- | --- | --- | --- | --- |
| H1 | Archmage Croaksworth | Brown and gold | a fat ordinary brown toad with warty glistening skin and a completely blank stare, a heavy gold crown slipping over one eye, a red velvet official sash with a medal, sitting on a tasseled velvet cushion | Gold crown catches a sharp highlight; skin has a wet sheen; he never moves |
| H2 | Ignatia Soot | Red | a tall elderly woman pyromancer, soaking wet crimson robe clinging and dripping, grey hair bun coming loose, proud grin, holding a wooden bucket of water that is burning with bright orange flames | The burning bucket lights her face and robe from below; steam glows orange; wet cloth reflects firelight |
| H3 | Grimsby the Necromancer | Black and green | a gaunt old necromancer with a long white beard and tattered black hood, glowing green eyes, one bony hand raised, beside an old high-backed wooden chair that also has glowing green eyes | Eyes cast green light on his beard and on the chair's carved wood; cold moonlight rim |
| H4 | Old Mossbeard | Moss green and grey | an ancient sleeping druid, eyes closed, snoring, an enormous grey beard holding a tiny mushroom town with lit windows and a little mayor's banner, mossy green robe, gnarled staff with a bird's nest | Tiny warm window lights in the beard; soft moss texture; dust motes around him |
| H5 | Gerald, Wizard of Mild Inconvenience | Beige | a polite middle-aged wizard in a beige knitted cardigan over a plain robe, small wand, apologetic smile, a tiny grey raincloud raining only on his own shoe | Knit texture; the raincloud casts a small shadow; one wet shoe shines |
| L1 | Red potion | Red | a round glass flask of glowing red liquid with a cork and wax seal | Glass refraction highlight; liquid glows from inside |
| L2 | Blue potion | Blue | a tall glass flask of swirling blue liquid with one bubble shaped like an eye | Inner glow, caustic light spot below |
| L3 | Green potion | Green | a square dusty bottle of thick green liquid with a skull sticker and cobwebs | Dust layer, sickly green glow |
| L4 | Scroll | Cream | a half unrolled parchment scroll with a red wax seal and frayed edges | Paper fibers, curled shadow |
| L5 | Rune stone | Grey and cyan | a heavy grey rune stone with a deep carved glowing cyan rune | Rune glow lights the carved edges |
| S | Spellbook (scatter) | Purple and gold | a thick ancient leather spellbook with small sharp teeth along the cover edge, ribbon bookmarks, gold clasp and corners, small flames licking one corner | Flames light the gold; leather creases; magical sparks |
| T | Toad (bonus multiplier) | Bright green | a small cheerful green toad standing up and holding a blank wooden sign above its head with both hands | Glossy skin highlight; sign wood grain; sign stays blank |

Readability test: at 1x (64x64) on a phone, the five premiums must be told apart by silhouette and main color alone.

## 5. Asset list

Native size is the final 1x size after cleanup. MJ aspect is the `--ar` to generate at. Any asset with a light source also gets a `_glow.png` mask (white where it emits light, transparent elsewhere, same size).

| Asset ID | What | Native size | MJ aspect | Notes |
| --- | --- | --- | --- | --- |
| A00a, A00b, A00c | Style anchors, one per direction (section 10, checkpoint 1): lineup of the 4 wizards and Croaksworth | reference only | 16:9 | The approved one's URL becomes ANCHOR_URL |
| H1 to H5 | Premium symbols | 64x64 | 1:1 | Glow masks for H2, H3, H4 |
| L1 to L5 | Low symbols | 52x52 in a 64x64 cell | 5:1 | One sprite sheet with all 5 so they match; glow masks for all |
| S | Scatter symbol | 64x64 | 1:1 | Glow mask |
| T | Toad symbol | 64x64 | 1:1 | Sign stays blank; the engine draws 2x to 100x |
| BG1a to BG1e | Base background, 5 layers: (a) night sky through tall windows, (b) back wall with arches and banners, (c) mid hall with bookshelves and floating candles, (d) near judges table and cauldrons, (e) foreground frame of candles and hanging banners at the screen edges only | 960x540 each | 16:9 | Generate the full scene, then split into layers with transparency; keep the reels area calm |
| BG2a to BG2e | Bonus background, 5 layers: (a) sky with big moon and clouds, (b) far crooked tower silhouette, (c) mid twisted trees, (d) pond with giant lily pads, (e) foreground reeds and cattails at the edges | 960x540 each | 16:9 | Same method as BG1 |
| BG2-red | Stage 3 sky variant: blood red sky, storm clouds | 960x540 | 16:9 | Replaces BG2a during stage 3 |
| AMB1 to AMB6 | Ambient layers: (1) dust motes sheet, (2) fireflies sheet, (3) candle flame loop, (4) light shafts (additive), (5) tileable fog strip, (6) background toad rain loop for stage 3 | sheets of 16x16 frames; candle 8x16; shafts 960x540; fog 960x96 | 1:1 or 16:9 | Ambient loops 8 to 12 frames |
| F1 | Reel frame: ornate carved stone and gold, 9-slice with 16 px corners | 48x48 source | 1:1 | Must stretch cleanly to 6x5, 6x6 and 6x7 boards |
| W1 | Spell wheel, wooden rim with gold rivets, 4 segments | 112x112 | 1:1 | Plus 4 segment icons, 28x28 each: fireball, purple swirl, toad, smoke puff; glow mask |
| P1 | Pond panel: stone basin with rippling dark water | 9-slice, 48x48 source, 16 px corners | 1:1 | Water area calm for the number overlay |
| M1 | Miscast Meter: frame 9-slice plus pip in two states, empty and charged (glowing green) | frame 48x48 source; pip 10x16 | 1:1 | Glow mask for the charged pip |
| U1 | UI panel 9-slice: carved stone and gold border, flat center | 48x48 source, 16 px corners | 1:1 | Used by every menu |
| U2 | Button 9-slice: normal, hover, pressed | 96x32 each | 3:1 | Pressed state shifts 2 px down |
| B1 | Buy card art: Bribe the Toad (100x). Toads raining down onto glowing reels | 160x240 | 2:3 | Top third kept calm for the title |
| B2 | Buy card art: Super Miscast (300x). Lightning striking a glowing green swamp | 160x240 | 2:3 | Top third kept calm for the title; glow mask |
| G1 | Logo emblem: a crowned toad on two crossed magic wands, empty gold banner below | 200x200 | 1:1 | No lettering; the title is hand-pixeled later |
| G2 | Big win banner frame, no text | 9-slice, 64x64 source | 4:1 | 4 tiers by palette swap: copper, silver, gold, rainbow cycling |
| G3 | Loading screen: a grey game cartridge on a wooden table at night, green magic light and smoke leaking from its slot | 960x540 | 16:9 | No console branding; glow mask |
| X1 to X6 | VFX keyframes: fireball (96x96), purple polymorph wave (64x64), smoke ring (64x64), lightning bolt (96x360), splash (64x64), pixel dust burst (24x24) | as listed | 1:1 | Glow masks for X1, X2, X4 |

## 6. Animation

Generators cannot make consistent animation frames. Use your animation or sprite skill if you have one; otherwise deliver keyframes plus a frame list for a human animator.

| Animation | Frames | Notes |
| --- | --- | --- |
| H1 idle | 6 | Only his throat pulses and light glints on the crown; he never blinks (the blink is saved for max win) |
| H2 idle | 8 | Bucket flames dance, steam curls, drips fall from her robe |
| H3 idle | 8 | The chair slowly turns its head; beard sways; eye glow pulses |
| H4 idle | 8 | Beard rises and falls with snoring, windows blink, the bird peeks out |
| H5 idle | 6 | Raincloud drips on his shoe; he shifts his weight awkwardly |
| Win loops H1 to H5, S, T | 10 to 16 each | Bigger poses, light flares, particles |
| X1 fireball | 10 | Crosses the board left to right with a trail |
| X2 polymorph | 8 | Wave sweeps one cell |
| X3 smoke ring | 8 | Rises and fades by dithering |
| X4 lightning | 6 | Plus 1 full-screen white flash frame |
| X5 splash | 8 | Toad landing in the Pond |
| X6 pixel dust | 6 | Symbol pop on a win |
| AMB1 to AMB6 | 8 to 12 | Seamless loops |

## 7. Cleanup pipeline (every asset)

Generated "pixel art" has uneven fake pixels and stray colors. The cleanup turns it into real pixel art, and the hand pass is where it becomes good.

1. Remove the background; save RGBA PNG. For layered backgrounds, split the scene into layers here.
2. Crop to the subject with a small margin.
3. Snap to native size and the locked palette with no automatic dithering and a hard alpha (script below), or use your pixel-conversion skill if it does this better.
4. **Hand pass (the most important step):** redraw faces, hands and eyes; fix silhouettes; rebuild shading as clean hue-shifted ramps; apply selective outlines; remove orphan pixels, banding and jaggies; add selective anti-aliasing on curves; push the lighting (rim light, cast shadows, glow spill). Use Aseprite, LibreSprite, Pixelorama or your pixel editing skill. Real hand edits are also required for ownership: purely AI-generated images are not copyrightable in the US.
5. Paint the `_glow.png` mask for every light source.
6. Check against section 9.

```python
from PIL import Image

def make_palette(hex_colors):
    flat = []
    for h in hex_colors:
        h = h.lstrip("#")
        flat += [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    flat += flat[:3] * (256 - len(hex_colors))  # pad to 256 entries
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    return pal

def pixelize(src, dst, size, palette, scale=2):
    w, h = size
    img = Image.open(src).convert("RGBA")
    small = img.resize((w, h), Image.Resampling.BOX)
    alpha = small.getchannel("A").point(lambda a: 255 if a > 127 else 0)
    rgb = small.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    out.save(dst.replace(".png", "_1x.png"))
    out.resize((w * scale, h * scale), Image.Resampling.NEAREST).save(dst)

# pal = make_palette(["#....", ...])  # the 64 locked colors
# pixelize("h1_raw.png", "symbols/H1_croaksworth.png", (64, 64), pal)
# pixelize("bg1a_raw.png", "backgrounds/BG1a_sky.png", (960, 540), pal)
```

Tested on Pillow 12.3. The script only gets an asset to a clean starting point; it never replaces the hand pass.

## 8. Folder structure and naming

All of this lives at the root of the private repo `hyphaemind/toadally-miscast` (section 0b).

```
art/
  _anchor/        A00a.png, A00b.png, A00c.png, palette.hex, palette_ramps.png
  _v1_archive/    everything made under brief v1, untouched
  symbols/        H1_croaksworth_1x.png, H1_croaksworth.png (2x), H1_croaksworth_glow_1x.png, ...
  backgrounds/    BG1a_sky_1x.png ... BG1e_foreground_1x.png, BG2a ... BG2e, BG2-red
  ambient/        AMB1_dust_sheet_1x.png, ...
  ui/             F1_reel_frame_9slice_1x.png, W1_spell_wheel_1x.png, P1_pond_9slice_1x.png, ...
  buy_cards/      B1_bribe_the_toad_1x.png, B2_super_miscast_1x.png (+ glow)
  branding/       G1_logo_emblem_1x.png, G2_banner_9slice_1x.png, G3_loading_1x.png
  vfx/            X1_fireball_key_1x.png, ...
  animations/     H1_idle_sheet_1x.png (horizontal strip, 1 row), ...
  _raw/           every untouched generator output, never deleted
  prompts.md      one entry per asset: ID, full prompt, parameters, seed, which result was picked, what was hand-edited
  qa_report.md    pass or fail per asset against section 9
```

1x files are the masters the game uses. 2x files are previews only.

## 9. QA checklist per asset

- [ ] Correct native size; only palette colors
- [ ] Clear light direction, rim light, cast shadow where it belongs
- [ ] Hue-shifted ramps, no pillow shading, no banding, no orphan pixels
- [ ] Selective outlines, no uniform black line, no blur
- [ ] Materials read correctly
- [ ] Hands, faces and eyes hand-fixed, no AI mush
- [ ] Reads at 1x on a phone screen in under a second
- [ ] Character clearly adult, believable proportions
- [ ] Glow mask present for every light source
- [ ] No text, logos or brands in the image
- [ ] Matches the approved anchor next to the other approved assets
- [ ] Hand edits logged in prompts.md

## 10. Checkpoints: stop and get approval

1. **Style direction, palette and anchor.** Make three style anchors, same lineup, one per direction:
    - **A00a Rich 16-bit:** bright and colorful, firmer outlines, classic console RPG polish.
    - **A00b Cinematic HD pixel (recommended):** strong colored lighting, glow, atmospheric depth, more realistic proportions and materials.
    - **A00c Dark storybook:** moodier and higher contrast, textured, desaturated world with saturated magic accents.

    Also test the 3 parameter settings from section 3 on the user's favorite. Then build a 64-color palette from the chosen anchor, organized as hue-shifted ramps, and show it. Wait for the user to pick a direction (or a mix), the parameters and the palette.
2. **First symbol.** Finish H1 completely (generate, clean up, hand pass, glow, idle animation) and wait for approval. This locks the quality bar.
3. **Each batch.** After premiums, after lows and specials, after backgrounds, after UI, and after VFX: show a contact sheet at 1x and 2x, plus one mockup of the assets composed on the screen layout from section 12.5, and wait for approval.

Never skip a checkpoint, and never change the palette after checkpoint 1.

## 11. Phase prompts (the user pastes these one at a time)

Every art phase ends the same way: show a contact sheet of that phase's assets at 1x and 2x, a mockup on the screen layout where it applies, list anything you are unsure about, update prompts.md and qa_report.md, commit and push to `hyphaemind/toadally-miscast`, then stop and wait.

**Phase 0: skills and private repos (skip if already done)**

```
Load your skills (section 0 of the master brief) and tell me which ones you loaded. Read the whole brief and look at the diagrams folder. Then do section 0b: check access to the hyphaemind GitHub org, show me an inventory of every slot-related repo and folder you can see, create the 3 private repos, verify each one is PRIVATE, set up Git LFS and .gitignore, and commit this brief and the diagrams folder into toadally-miscast/docs/. Do not import existing code yet; wait for my go-ahead on the inventory. Stop.
```

**Phase 1: style direction, palette and anchor**

```
We are switching to brief v2. Reload your skills, reread the whole brief, and move all v1 art into art/_v1_archive/. Do checkpoint 1 only: make style anchors A00a, A00b and A00c, run the parameter test on the strongest one, then build a 64-color hue-shifted palette from it. Show all of it side by side. Do not make any other asset. Stop and wait for my pick.
```

**Phase 2: first symbol (sets the quality bar)**

```
Direction [A00a, A00b, A00c or a mix], parameters [setting] and the palette are approved. Lock the palette in art/_anchor/palette.hex. Make H1 Archmage Croaksworth fully finished: generate, clean up, full hand pass, glow mask, and the idle animation. Run the section 9 QA on it and show it on the screen layout. Stop and wait for approval.
```

**Phase 3: the other premiums**

```
H1 is approved [plus any notes]. Make H2 to H5 to the same standard as H1, including glow masks and idle animations from section 6. Use H1 and the anchor as references. Show all five premiums side by side at 1x. Stop and wait.
```

**Phase 4: lows and specials**

```
H2 to H5 are approved [plus any notes]. Make L1 to L5 as one sprite sheet, then S (Spellbook) and T (Toad), with glow masks. Make the win loops for H1 to H5, S and T. Show a full 6x5 board mockup with every symbol. Stop and wait.
```

**Phase 5: backgrounds and ambient life**

```
Phase 4 is approved [plus any notes]. Make BG1a to BG1e, BG2a to BG2e, BG2-red, the loading screen G3, and the ambient layers AMB1 to AMB6. Show both scenes composed with all layers and the board in place, plus a short note on how each layer should move in parallax. Stop and wait.
```

**Phase 6: UI, buy cards and branding**

```
Phase 5 is approved [plus any notes]. Make F1, W1 with its 4 segment icons, P1, M1 with both pip states, U1, U2 in all 3 states, B1, B2, G1 and G2 with its 4 tier palette swaps. Show the 9-slice pieces stretched to 3 sizes, and the buy bonus menu mocked up with B1 and B2. Stop and wait.
```

**Phase 7: effects and animations**

```
Phase 6 is approved [plus any notes]. Make the VFX keyframes X1 to X6 with glow masks and their animations from section 6. If you cannot animate, deliver keyframes plus a frame list for a human animator. Stop and wait.
```

**Phase 8: final QA and handoff**

```
Phase 7 is approved [plus any notes]. Run the section 9 QA on every asset, fix anything that fails, and confirm the folder structure in section 8 is complete. Deliver: the final qa_report.md, the complete prompts.md, one full-screen mockup of the base game and one of the bonus at stage 3, and a list of anything still missing or flagged.
```

## 12. Full game design reference (context)

This is the complete game design from the concept doc, so your art matches how the game plays.

### 12.1 Concept at a glance

| Item | Value |
| --- | --- |
| Working title | Toadally Miscast |
| Setting | Pixeldorf, a kingdom inside a cursed game cartridge, ruled for 43 years by a toad nobody noticed was a toad. Every spell now makes toads |
| Grid | 6x5 scatter pays (8+ anywhere) with tumbles; grows to 6x6 and 6x7 in the bonus |
| Hook | The Miscast Meter: dead spins in free spins charge a 3-stage meter that grows the board and powers up the Toads |
| Target RTP | 96.2% across all modes (to be confirmed) |
| Max win | 10,000x bet |
| Volatility | High |
| Bet modes | Base 1x, Bribe the Toad 100x, Super Miscast 300x |
| Tone | Deadpan absurd comedy in a rich, immersive world. Original characters only |

### 12.2 Character jokes (for expressions and idle animations)

| ID | Joke the art should sell |
| --- | --- |
| H1 Croaksworth | Has ruled for 43 years. Is a toad. Signs every law by sitting on it. Never moves; he blinks only on a max win |
| H2 Ignatia Soot | Can only set water on fire. Banned from every lake, bathhouse and soup kitchen |
| H3 Grimsby | Can only raise things that were never alive. His undead army is furniture; his top general is a chair |
| H4 Old Mossbeard | Asleep since 1402. His beard holds a mushroom town that elected its own mayor |
| H5 Gerald | Wizard of Mild Inconvenience. Knows three spells: one wet sock, a slightly wobbly table, soup a bit too hot |
| L1 to L5 | Labels: Liquid Confidence (mostly gravy); Mana, do not shake, it remembers; Best before 1347; Terms and Conditions of Sorcery, page 1 of 4,000; a rune that says LOL in Old Dwarvish |
| S | The spellbook bites |
| T | Every Toad is a registered voter and a possible Archmage candidate |

### 12.3 Bonus features

- **Archmage Sneeze (base game):** on a random base spin Croaksworth sneezes and fires Fireball (wipes all lows) or Polymorph (one low becomes a premium everywhere). Green flash, 2 px shake, then tumbles.
- **Scatter tease (base game):** with 3 Spellbooks showing, the last reels slow, the board dims and the books rattle.
- **Free spins trigger:** 4, 5 or 6 Spellbooks give 10, 12 or 15 spins. Books fly to the center, slam together, white flash, cut to the night swamp. 3+ Spellbooks in free spins add 5 spins.
- **Spell wheel:** every free spin opens with one spell:

| Spell | Effect | On screen |
| --- | --- | --- |
| Fireball | Burns every low symbol, gaps tumble in | Giant pixel fireball crosses the board, lows crumble to ash |
| Polymorph | One low type becomes one premium everywhere | Purple wave sweeps the reels, symbols flip like cards |
| Toad Rain | 1 to 4 Toads land with 2x to 100x plates | Toads drop from the sky, slap onto cells, plates flip up |
| Fizzle | Nothing, but the meter still charges | The wand droops and coughs out a sad smoke ring |

- **Toads and the Pond:** on a win, Toads hop onto the win counter and multiply it. On a dead spin, they hop into the Pond beside the board and its number ticks up.
- **Miscast Meter, 3 stages:** every dead spin adds 1 charge:

| Stage | Charges | Reward | On screen |
| --- | --- | --- | --- |
| 1. Catastrophic Miscast | 3 | +3 spins; the Pond total adds to every later winning spin's Toads | Lightning strike, the swamp glows green |
| 2. Toadquake | 6 | +3 spins; board grows to 6x6; Pond doubles | Heavy shake, a new row of reels erupts from the ground |
| 3. Toadpocalypse | 9 | +3 spins; board grows to 6x7; every Toad Rain drops at least 2 Toads | Sky turns red and it rains toads in the background until the bonus ends |

- **Buy options:** Bribe the Toad (100x): 10 spins at stage 0. Super Miscast (300x): 10 spins already at stage 1, Pond at 5x.

### 12.4 Bonus flow (diagrams/bonus_flow.png)

1. Spell is cast (1 of 4 spells).
2. Board resolves (pays and tumbles).
3. Spin pays? Yes: Toads multiply the win (plus the Pond after stage 1), then the next spin.
4. No: Toads hop to the Pond, meter +1.
5. Stage up (at 3, 6 and 9 charges)? Yes: Miscast stage up (+3 spins, Pond powers up, board grows at 6 and 9), then the next spin. No: next spin, or the bonus ends.

### 12.5 Screen layout (diagrams/screen_layout.png)

The reels own the center; everything that drives the bonus sits right beside them. At 960x540 native the 6x7 board is 384x448.

```
+----------------------------------------------------------------+
| [ LOGO ]           (spell wheel)       background note        |
|                  +---------------+                 [ POND    ] |
|                  |               |                 [ banked  ] |
| [ CROAKSWORTH ]  |  6x5 REELS    |                 [ Toads   ] |
| [ the judge   ]  |  grows to 6x7 |                 [ MISCAST ] |
|                  |               |                 [ METER   ] |
|                  +---------------+                 [ 9 pips  ] |
| [Bet] [Balance]        [ CAST ]          [Autoplay] [Buy bonus] |
+----------------------------------------------------------------+
```

- Background: contest hall in the base game, night swamp in the bonus. Keep the reels area calm in both; the foreground layer only frames the edges.
- Portrait mobile: reels stay centered, Croaksworth and the spell wheel move above the board, the Pond and the meter share one strip below it.

### 12.6 Visual effects and win presentation

| Event | Animation | Length | Sound (chiptune) |
| --- | --- | --- | --- |
| Spin | Reels blur with a 2-frame motion smear | Loop | Short square-wave whoosh |
| Spellbook lands | Book slams down, pages flap, 1 px shake | 0.4 s | Low thud and chime |
| 3 Spellbooks showing | Last reels slow, board dims, books rattle | Until stop | Rising arpeggio |
| Free spins trigger | Books fly to center, collide, white flash, cut to the swamp | 2.5 s | Fanfare |
| Tumble | Winners burst into pixel dust, new symbols drop with a small bounce | 0.3 s each | Pitch rises per tumble |
| Fireball | Fireball crosses the board, lows crumble to ash | 1.2 s | Noise-channel roar |
| Polymorph | Purple wave, symbols flip like cards | 0.8 s | Sparkle run |
| Toad Rain | Toads fall, slap onto cells, plates flip up | 0.3 s per Toad | Croak, higher for bigger plates |
| Fizzle | Wand droops, sad smoke ring, a meter pip lights | 0.6 s | Deflating chiptune trombone |
| Toads to Pond | Toads hop in an arc into the Pond, splash, number ticks up | 0.5 s | Splash |
| Stage up | Lightning, palette shift, 4 px shake, a row of reels erupts | 2 s | Thunder and bass drop |
| Big wins | Mildly Magical, Concerning, Alert the Council, TOADALLY: each tier adds more falling toads and color cycling | 3 to 8 s | Layered jingle per tier |
| Max win | Croaksworth finally blinks. Gold flash, banner: You Are Now Legally a Toad | 6 s | Full theme |

Tricks that make it look expensive: glow masks as additive bloom; color cycling for water, fire and magic; whole-pixel shake; 5-layer parallax plus particles and light shafts; dithered wipes instead of fades; idle life on every premium; an optional CRT scanline filter, off by default.

### 12.7 Base slot template (diagrams/base_template.png)

Every slot is a game pack plugged into one shared base template, so menus, buy screens and win presentation are built once to a premium standard.

| Template component | What it must do | Quality bar |
| --- | --- | --- |
| Reel engine | Any grid size, rows that grow mid-round, tumbles, anticipation | 60 fps on a mid-range phone; a pixel mode |
| Book player | Plays a round's events in order, hands each to the game's handler | No game logic in the frontend |
| Buy bonus menu | One card per buy mode, built from the bet modes in the math config | Animated cards, clear cost, confirm step |
| UI bar and settings | Bet, balance, spin, turbo, autoplay, sound, reduced motion | Same layout every game, only the skin changes |
| Paytable and rules | Generated from the math config | No hand-typed numbers |
| Win presentation | Highlights, roll-ups, big win tiers with per-game names and art | Celebrations only when the win beats the bet |
| Intro and loading | Branded loader, feature intro slides | Assets load per scene |
| Layout | Landscape desktop and portrait mobile, safe areas | Layout slots, no hard-coded positions |
| Text and currency | Localization keys, currency from the RGS | No text baked into images |

Each game pack brings: math output, theme tokens (palette, fonts, skins, sounds), symbol art, handlers for its own events, big win names and art, intro slides, buy card art and preview loops.

Menu rules that affect your art: the buy menu is a full-screen overlay with one big card per mode and a 3 to 5 second looping preview of the feature (B1 loops Toad Rain, B2 loops the stage 1 lightning); every panel, button and card is a 9-slice sprite; one motion language for all panels; pixel mode means nearest filtering, integer scaling and pixel fonts. Glow masks are rendered by the engine as additive bloom, so keep them separate files.

### 12.8 Math (not your job, for context)

Every bonus outcome is pre-computed in Stake Engine's math SDK and stored in a book; the frontend only animates events (spellCast, toadDrop, toadToPond, meterCharge, stage up). The Pond and the meter live inside one round. Board growth needs separate reel strips for 6x5, 6x6 and 6x7. Tuning targets: about 1 in 2 bonuses reach stage 1, 1 in 6 stage 2, 1 in 25 stage 3, so stage 3 art should feel like a rare event.

### 12.9 Compliance that affects art

- Original characters only; no parody of a specific franchise.
- Every character clearly adult.
- No Stake or Kick branding.
- Nothing offensive, explicit or in poor taste.
- Win banners and celebrations only for wins bigger than the bet.
- Paid Midjourney plan (Pro or Mega if the company grosses over $1,000,000 a year).
- Real hand edits on every asset (purely AI-generated images are not copyrightable in the US).
