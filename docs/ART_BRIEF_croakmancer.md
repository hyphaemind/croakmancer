# Art brief v3: Croakmancer (premium stylized 2D wizard slot)

You are the art agent for a slot game called Croakmancer. Your job is to produce every visual asset in section 5 as premium, polished, stylized 2D game art with animation that impresses, organized as in section 8, with a prompt log. Never use em dashes in anything you write.

## How this brief is used

- This file is the master brief, version 3. Keep it loaded as your reference for the whole project. It is never repeated in later messages.
- **v3 replaces every earlier look.** There is no pixel art and no grotesque horror style anymore. Move all earlier art (v1, v2 and the horror tests) into `art/_archive/` (never delete it) and do not use it as a style reference.
- The work runs in 9 phases, 0 to 8 (section 11). Phase 0 sets up the private repos (section 0b); skip it if already done. The user sends one phase prompt at a time. Do only that phase, then stop and wait.
- Between phases the user sends feedback. Apply it to the named assets before the next phase and log the change in prompts.md.
- Never start a phase on your own, never merge phases, never redo an approved asset unless asked.
- At the start of every phase, reread sections 2, 2b, 3 and 9.
- Sections 0 to 11 are your instructions. Section 12 is the full game design for context, not extra tasks.
- The `diagrams/` folder holds `bonus_flow.png`, `screen_layout.png` and `base_template.png`, also described in text in section 12.

## 0. Load your skills first (mandatory)

1. List every skill available to you.
2. Load every skill related to: image generation, Midjourney or prompt writing, illustration or paint-over, upscaling, background removal, layer separation or inpainting, Spine or 2D animation, VFX or particles, sprite sheets and texture atlases, image QA.
3. A skill named `pixel-slot-art-prompts` is obsolete for this game: use only its general technique (prompt structure, references, consistency), never its pixel style or sizes.
4. For every step, use a loaded skill that covers it instead of improvising.
5. This brief wins on style, sizes, asset list, file names and content rules; a skill wins only on technique.

If you cannot run Midjourney (or another generator) yourself, write the prompts, give them to the user, and continue from the images they send back.

## 0b. Save everything to private repos on the hyphaemind org (before any art)

1. **Check access** to create repos in the `hyphaemind` GitHub org. If you cannot, stop and tell the user.
2. **Inventory** every slot-related repo, folder and file you can see and show the list.
3. **Create these repos, all private:**

| Repo | Holds |
| --- | --- |
| `hyphaemind/toadally-miscast` | This game: `docs/` (this brief, `diagrams/`), `art/` (section 8), `math/`, `frontend/` |
| `hyphaemind/slot-template` | The shared base template every slot plugs into (section 12.7) |
| `hyphaemind/slot-studio` | Cross-game material: skills, briefs, design system notes, an index of all slot repos |

4. **Verify private** after creating each repo (for example `gh repo view hyphaemind/<name> --json visibility` must say PRIVATE). If any is public, stop and tell the user.
5. **Existing work:** never delete, rename, transfer or change visibility of an existing repo; ask before importing one; never overwrite an existing repo with one of these names.
6. **Large files:** Git LFS for `*.png`, `*.psd`, `*.webp`, `*.spine`, `*.atlas`, `*.mp4`, `*.wav`, `*.ogg`.
7. **Secrets:** `.gitignore` for `.env`, keys, tokens, credentials. Never commit credentials.
8. **Commit and push** at the end of every phase, for example `Phase 3: premiums H2 to H5`.

## 1. The game in one paragraph

Pixeldorf is a magical kingdom ruled for 43 years by King Croakus the Unblinking, who turned out to be an ordinary toad. Every spell now accidentally makes toads. In the bonus, a Hex Wheel casts Fireball, Transmute, Toad Storm or Dud each spin; Hex Toads carry multipliers; dead spins bank Hex Toads in the Royal Hoard and charge a 3-stage Backfire Candles that grows the board from 6x5 to 6x7. Tone: funny and characterful, inside a world that looks gorgeous and expensive.

## 2. Art direction (non-negotiable)

The target is the polish of a top-tier slot release or a high-end animated feature: stylized, appealing, characterful, richly lit, instantly readable. Not cute baby proportions, not grotesque, not pixel art. Every frame on screen should look like a finished illustration.

| Rule | Value |
| --- | --- |
| Display target | 1920x1080 landscape and 1080x1920 portrait at 1x. All masters are made at 2x |
| Symbol cell | 128x128 at 1x (masters 256x256). The 6x7 board is 768x896 at 1x and fits 1080 tall with room for UI |
| Shape language | Bold, readable silhouettes; clear primary shape per character; exaggerated but appealing proportions |
| Rendering | Hand-painted look with clean crisp edges, controlled texture, no muddy areas, no noisy AI detail |
| Lighting | Cinematic: warm key light from the top left, colored rim light on every character and symbol, light sources that light their surroundings |
| Color | Rich jewel tones on characters and symbols, darker and less saturated backgrounds so symbols pop; each premium owns one main color |
| Symbols | Premiums are character bust portraits (head and shoulders) on a framed backplate; frame material rises with value (stone, bronze, silver, gold, ornate gold). Lows are glossy magical objects with inner glow |
| Glow | Every light source also exported as a separate additive glow layer for engine bloom |
| Depth | Backgrounds in 5 parallax layers plus particles, light shafts and fog |
| Animation | Spine 2D skeletal animation for characters and UI (section 6), particles and flipbooks for VFX, 60 fps target |
| Text | Never inside images. All words and numbers are added by the engine |

## 2b. What "impressive" means (the quality bar)

- **Thumbnail test:** a screenshot of the game at phone size must look premium and make someone want to tap it.
- **Instant read:** every symbol recognized in under half a second at 128x128 on a phone, by silhouette and color alone.
- **Light sells it:** rim light separates every character from the background; glows actually light nearby surfaces (Ignatia's burning bucket lights her face from below; Grimsby's eyes tint his chair green).
- **Alive at rest:** characters breathe, blink and react; candles flicker, banners sway, fog drifts, fireflies wander. Only Croakus is perfectly still, which is the joke.
- **Juicy wins:** every win has anticipation, impact and payoff: squash and stretch, flashes, particles, screen shake, a satisfying count-up.
- **Cohesion:** one light direction, one palette logic, one level of detail across every asset.

Avoid: muddy midtones, flat lighting, busy noisy texture, AI artifacts (melted hands, extra fingers, warped faces, nonsense ornaments, garbled details), stiff front-on poses, symbols that blur together in color, backgrounds that compete with the reels.

## 3. Prompt rules

Prompt order, always: asset phrase, subject with concrete details (pose, expression, outfit, props, materials), lighting, style block, framing, background, parameters.

Style block (direction A, the default until checkpoint 1 picks one):

```
premium fantasy slot game art, stylized hand-painted 2D illustration, high-end animated feature character design, bold readable shapes, appealing exaggerated proportions, rich cinematic lighting, warm key light from the top left, colored rim light, jewel-tone colors, polished painterly texture, crisp clean edges
```

Direction B block: `stylized 3D animated feature film render, soft subsurface skin, clay-like materials, cinematic lighting, colored rim light, rich saturated colors, crisp clean silhouette`

Direction C block: `bold graphic cel-shaded illustration, clean confident linework, two-tone shading with crisp shadow shapes, punchy saturated colors, strong rim light, crisp clean edges`

Framing: `bust portrait, head and shoulders, three-quarter view, centered` for premiums; `single object, centered` for lows; `no characters, layered depth, darker toward the center` for backgrounds. Background for cutouts: `plain solid dark navy background`.

Shared Midjourney suffix (V8.2 is the current default):

```
--stylize 250 --sref ANCHOR_URL --no pixel art, photo, blurry, muddy colors, text, watermark, logo, baby proportions, gore, horror
```

In phase 1, test `--stylize 100`, `250` and `500` on one prompt and lock the user's pick. Generate at the highest resolution offered (HD when available).

Consistency on V8: the Edit Model with up to 4 reference images of the approved character. `--oref` is V7 only; `--cref` is not supported on V7 or V8. Seeds give near matches, not exact ones. Check docs.midjourney.com when unsure.

Other generators: keep the prompt text and map aspect ratio, negative prompt, style reference and seed to that tool's fields.

Content rules (hard): every character clearly adult; no franchise names, existing characters, game titles, console brands or living artists in prompts, and no other artists' work as references; no Stake or Kick branding; nothing explicit, gory or in poor taste.

## 4. Characters and symbols

| ID | Name | Main color, frame | Subject for prompts | Light and acting notes |
| --- | --- | --- | --- | --- |
| H1 | King Croakus the Unblinking | Brown and gold, ornate gold frame | a fat dignified brown toad with glossy warty skin and a completely blank stare, a heavy gold crown slipping over one eye, a red velvet sash with a medal | Crown catches a sharp highlight; skin has a wet sheen; he never moves except on max win |
| H2 | Ignatia Soot | Crimson, gold frame | a tall elderly woman pyromancer with a proud grin, soaking wet crimson robe, silver hair bun coming loose, holding up a wooden bucket of water that is burning with bright flames | The burning bucket lights her face from below; glowing steam; wet cloth reflects firelight |
| H3 | Grimsby the Necromancer | Black and toxic green, silver frame | a gaunt old necromancer with a long white beard and tattered black hood, glowing green eyes, beside an old high-backed wooden chair that also has glowing green eyes | Eyes cast green light on his beard and the chair; cold moonlight rim |
| H4 | Old Mossbeard | Moss green, bronze frame | an ancient sleeping druid, eyes closed, snoring, an enormous grey beard holding a tiny mushroom village with lit windows, mossy robe, bird nest on his staff | Tiny warm window lights in the beard; soft moss texture; floating spores |
| H5 | Gerald, Wizard of Mild Inconvenience | Beige and blue, stone frame | a polite middle-aged wizard in a beige knitted cardigan over a plain robe, apologetic smile, a tiny grey raincloud raining on his head | Knit texture; the cloud casts a soft shadow; rain droplets catch light |
| L1 | Red potion | Red | a round glass flask of glowing red liquid with a cork and wax seal | Glass refraction, inner glow |
| L2 | Blue potion | Blue | a tall glass flask of swirling blue liquid with one bubble shaped like an eye | Inner glow, caustic light |
| L3 | Green potion | Green | a square bottle of thick bubbling green liquid with a small skull label | Sickly glow, bubbles |
| L4 | Scroll | Gold and cream | a rolled parchment scroll with a red wax seal and a gold ribbon | Warm highlight on the seal |
| L5 | Rune stone | Cyan | a heavy carved stone with a deep glowing cyan rune | Rune glow lights the carved edges |
| S | Hexbook (scatter) | Purple and gold | a thick ancient leather hexbook with small sharp teeth along the cover edge, ribbon bookmarks, gold clasp, magical flames licking one corner | Flames light the gold; sparks; reads as the most special symbol |
| T | Hex Toad (bonus multiplier) | Bright green | a small cheerful green toad standing up and holding a blank wooden sign above its head with both hands | Glossy skin; sign stays blank for the engine's 2x to 100x |

## 5. Asset list

Sizes are 1x display sizes; deliver 2x masters plus the layered source. Any asset with a light source gets a `_glow` layer.

| Asset ID | What | 1x size | MJ aspect | Notes |
| --- | --- | --- | --- | --- |
| SF-A, SF-B, SF-C | Style frames, one per direction (checkpoint 1): H1 symbol plus a 3x3 symbol mock on a crop of the base background | 1920x1080 | 16:9 | The approved one becomes ANCHOR_URL |
| H1 to H5 | Premium bust symbols on framed backplates | 128x128 | 1:1 | Layered PSD split for rigging (section 6) |
| L1 to L5 | Low symbols | 128x128 | 1:1 | One generation each, matched lighting |
| S | Scatter symbol | 128x128 | 1:1 | Must outshine every other symbol |
| T | Hex Toad symbol | 128x128 | 1:1 | Sign stays blank |
| BG1a to BG1e | Base background, 5 layers: (a) night sky through tall windows, (b) back wall with arches and banners, (c) mid hall with bookshelves and floating candles, (d) judges table and cauldrons, (e) foreground candles and banners at the edges only | 1920x1080 each, plus portrait 1080x1920 versions | 16:9 and 9:16 | Center stays calm and darker behind the reels |
| BG2a to BG2e | Bonus background, 5 layers: (a) sky with a huge moon, (b) far crooked tower, (c) twisted trees, (d) pond with giant lily pads, (e) foreground reeds at the edges | same | same | Same rules |
| BG2-red | Stage 3 sky: blood red storm sky | same | same | Replaces BG2a during stage 3 |
| AMB1 to AMB6 | Ambient: dust motes, fireflies, candle flame, light shafts (additive), fog strip, background toad rain for stage 3 | sprite sheets or tiles | various | Seamless loops |
| F1 | Reel frame: carved stone and gold, 9-slice | 96x96 source, 32 px corners | 1:1 | Stretches cleanly to 6x5, 6x6 and 6x7 |
| W1 | Hex Wheel with 4 segment icons (fireball, purple swirl, toad, smoke puff) | 224x224, icons 56x56 | 1:1 | Rig the wheel for spinning |
| P1 | Royal Hoard panel: stone basin with dark rippling water | 9-slice, 96x96 source | 1:1 | Calm area for the number |
| M1 | Backfire Candles frame plus pip in two states (empty, glowing green) | frame 9-slice 96x96; pip 20x32 | 1:1 | Glow for the charged pip |
| U1 | UI panel 9-slice: carved stone and gold | 96x96 source, 32 px corners | 1:1 | Used by every menu |
| U2 | Button: normal, hover, pressed | 192x64 each | 3:1 | Pressed state darker and 2 px lower |
| B1 | Buy card art: Bribe the King (100x), toads raining onto glowing reels | 320x480 | 2:3 | Top third calm for the title |
| B2 | Buy card art: Royal Backfire (300x), lightning striking a glowing green swamp | 320x480 | 2:3 | Same |
| G1 | Logo emblem: a crowned toad on two crossed magic wands, empty gold banner | 512x512 | 1:1 | No lettering; title is designed separately |
| G2 | Big win banner frame, no text, 4 tiers: bronze, silver, gold, rainbow | 9-slice, 128x128 source | 4:1 | Rig for a burst-in animation |
| G3 | Loading screen: the great doors of the Hex Hour hall at night, green magic light spilling through the cracks, a crowned toad silhouette above the doors | 1920x1080 plus portrait | 16:9 and 9:16 | Glow layer |
| X1 to X6 | VFX: fireball, transmute wave, smoke ring, lightning bolt, splash, win sparkle burst | flipbooks at 30 fps | 1:1 | Plus particle textures (sparks, embers, droplets, stars) |

## 6. Animation (this is what impresses)

Use a Spine or 2D animation skill if you have one. If you cannot animate, deliver rig-ready layered PSDs plus a written rig and animation plan for a human animator.

**Rig-ready layers for every premium:** head, eyes, eyelids, pupils, brows, mouth shapes (closed, open, smile, talk), torso, arms, hands, beard or hair in segments, robe or cape in segments, props (crown, bucket, chair, cloud), effects (flames, steam, glow). Paint hidden areas behind each part so nothing tears when it moves.

| Animation | Length | Content |
| --- | --- | --- |
| Premium idle | 2 to 4 s loop | Breathing, blinks, secondary motion with physics on beards, robes and flames |
| Premium win | 1.5 to 2 s | Anticipation, big pose, light flare, particles, return to idle |
| H1 idle | loop | Perfectly still; only a light glint crosses the crown |
| H1 max win | 3 s | He finally blinks, slowly. Hold. Gold explosion |
| H2 win | 2 s | Raises the burning bucket, flames roar, steam bursts |
| H3 win | 2 s | The chair stands up and bows |
| H4 win | 2 s | Snores so hard the mushroom village lights all switch on |
| H5 win | 2 s | Smiles bravely as the raincloud pours harder |
| Lows, S, T | 1 to 1.5 s win each | Pop, spin or shine; S snaps its teeth; T lifts its sign |
| Symbol land | 0.2 s | Squash on landing, settle |
| W1 Hex Wheel | per spin | Spin up, tick past segments, overshoot, land, chosen segment flares |
| G2 big win banner | 3 to 8 s | Burst in, coin and toad particles, tier upgrade flashes |

## 7. Production pipeline (every asset)

1. Generate at the highest resolution, pick the best of 4, log it.
2. Upscale to at least the 2x master size with an AI upscaler.
3. **Paint-over pass (required):** fix faces, eyes, hands and anatomy; simplify noisy areas; sharpen silhouettes and edges; unify light direction and rim light; push color separation between symbols. Real hand edits are also required for ownership: purely AI-generated images are not copyrightable in the US.
4. Remove the background with clean alpha (no halos, no fringes).
5. For characters, split into rig-ready layers and inpaint hidden areas (section 6). For backgrounds, split into the 5 parallax layers and inpaint behind each.
6. Paint the `_glow` layer for every light source.
7. Export: 2x master PNG, 1x PNG, layered PSD. For animation: Spine project and exported atlases (target max texture size 2048x2048 for mobile).
8. Check against section 9 and show the asset on the screen layout.

## 8. Folder structure and naming

All of this lives at the root of the private repo `hyphaemind/toadally-miscast` (section 0b).

```
art/
  _anchor/        SF-A.png, SF-B.png, SF-C.png, approved_direction.md
  _archive/       all earlier art (pixel v1, v2, horror tests), untouched
  symbols/        H1_croakus_1x.png, H1_croakus_2x.png, H1_croakus_glow_2x.png, H1_croakus.psd, ...
  backgrounds/    BG1a_sky_2x.png ... BG1e_foreground_2x.png, portrait/, BG2a ... BG2e, BG2-red
  ambient/        AMB1_dust_sheet.png, ...
  ui/             F1_reel_frame_9slice_2x.png, W1_spell_wheel_2x.png, ...
  buy_cards/      B1_bribe_the_king_2x.png, B2_royal_backfire_2x.png (+ glow)
  branding/       G1_logo_emblem_2x.png, G2_banner_9slice_2x.png, G3_loading_2x.png
  vfx/            X1_fireball_flipbook.png, particles/, ...
  spine/          H1_croakus/ (project, json, atlas, png), ...
  _raw/           every untouched generator output, never deleted
  prompts.md      per asset: ID, full prompt, parameters, seed, pick, what was painted over
  qa_report.md    pass or fail per asset against section 9
```

## 9. QA checklist per asset

- [ ] Correct sizes: 1x, 2x master and layered source
- [ ] Passes the thumbnail test and the half-second read at 128x128 on a phone
- [ ] One light direction, rim light present, glows light their surroundings
- [ ] No AI artifacts: hands, eyes, faces, ornaments and edges all clean
- [ ] Clean alpha, no halos or fringes
- [ ] Color clearly different from every other symbol
- [ ] Character clearly adult and appealing
- [ ] Rig-ready layers with hidden areas painted (characters), parallax layers (backgrounds)
- [ ] Glow layer for every light source
- [ ] No text, logos or brands in the image
- [ ] Matches the approved style frame next to the other approved assets
- [ ] Paint-over edits logged in prompts.md

## 10. Checkpoints: stop and get approval

1. **Style direction.** Make three style frames, same content (H1 symbol plus a 3x3 symbol mock on a background crop):
    - **SF-A Painterly fantasy (recommended):** hand-painted storybook richness, warm cinematic light.
    - **SF-B Stylized 3D look:** animated-feature render quality, soft materials, rendered to 2D.
    - **SF-C Bold cel-shaded:** clean linework, crisp shadow shapes, punchy color.

    Run the parameter test on the strongest one. Wait for the user to pick a direction (or a mix) and the parameters.
2. **First symbol.** Finish H1 completely (art, paint-over, layers, glow, idle and max win animation or rig plan) and show it on the screen layout. This locks the quality bar.
3. **Each batch.** After premiums, lows and specials, backgrounds, UI and VFX: show a contact sheet, an on-screen mockup, and any animation as a short video or GIF. Wait for approval.

Never skip a checkpoint.

## 11. Phase prompts (the user pastes these one at a time)

Every art phase ends the same way: contact sheet, on-screen mockup, animations as video or GIF where they exist, open questions, prompts.md and qa_report.md updated, commit and push to `hyphaemind/toadally-miscast`, then stop and wait.

**Phase 0: skills and private repos (skip if already done)**

```
Load your skills (section 0 of the master brief) and tell me which ones you loaded. Read the whole brief and the diagrams. Do section 0b: check access to the hyphaemind GitHub org, show me an inventory of slot-related repos and folders, create the 3 private repos, verify each is PRIVATE, set up Git LFS and .gitignore, and commit this brief and the diagrams into toadally-miscast/docs/. Do not import existing code yet. Stop.
```

**Phase 1: style direction**

```
We are switching to brief v3: no pixel art, no horror style. Reload your skills, reread the whole brief, and move all earlier art into art/_archive/. Do checkpoint 1 only: make style frames SF-A, SF-B and SF-C, then run the parameter test on the strongest. Show them side by side at full size and at phone size. Do not make any other asset. Stop and wait for my pick.
```

**Phase 2: first symbol (sets the quality bar)**

```
Direction [SF-A, SF-B, SF-C or a mix] and parameters [setting] are approved. Make H1 King Croakus the Unblinking fully finished: art, paint-over, rig-ready layers, glow, idle and max win animation (or the rig plan if you cannot animate). Run the section 9 QA and show it on the screen layout. Stop and wait.
```

**Phase 3: the other premiums**

```
H1 is approved [plus notes]. Make H2 to H5 to the same standard, with layers, glow, idle and win animations from section 6. Show all five premiums side by side at 128x128. Stop and wait.
```

**Phase 4: lows and specials**

```
H2 to H5 are approved [plus notes]. Make L1 to L5, S and T with glow layers and win animations, plus the symbol land animation. Show a full 6x5 board mockup. Stop and wait.
```

**Phase 5: backgrounds and ambient life**

```
Phase 4 is approved [plus notes]. Make BG1a to BG1e, BG2a to BG2e and BG2-red in landscape and portrait, the loading screen G3, and ambient layers AMB1 to AMB6. Show both scenes composed with the board, plus a short parallax preview video. Stop and wait.
```

**Phase 6: UI, buy cards and branding**

```
Phase 5 is approved [plus notes]. Make F1, W1 with its icons and spin animation, P1, M1, U1, U2, B1, B2, G1 and G2 with its 4 tiers and burst-in animation. Show 9-slices stretched to 3 sizes and the buy bonus menu mocked up with B1 and B2. Stop and wait.
```

**Phase 7: effects**

```
Phase 6 is approved [plus notes]. Make VFX X1 to X6 as flipbooks plus the particle textures, with glow. Show each effect playing over the board. Stop and wait.
```

**Phase 8: final QA and handoff**

```
Phase 7 is approved [plus notes]. Run the section 9 QA on every asset, fix failures, confirm the section 8 folder structure. Deliver the final qa_report.md, complete prompts.md, a full-screen mockup of the base game and of the bonus at stage 3 in landscape and portrait, and a list of anything missing or flagged.
```

## 12. Full game design reference (context)

This is the complete game design, so your art matches how the game plays.

### 12.1 Concept at a glance

| Item | Value |
| --- | --- |
| Working title | Croakmancer |
| Setting | Pixeldorf, a magical kingdom ruled for 43 years by a toad nobody noticed was a toad. Every spell now makes toads |
| Grid | 6x5 scatter pays (8+ anywhere) with tumbles; grows to 6x6 and 6x7 in the bonus |
| Hook | The Backfire Candles: dead spins in Hex Hour charge a 3-stage meter that grows the board and powers up the Hex Toads |
| Target RTP | 96.2% across all modes (to be confirmed) |
| Max win | 10,000x bet |
| Volatility | High |
| Bet modes | Base 1x, Bribe the King 100x, Royal Backfire 300x |
| Tone | Deadpan absurd comedy in a rich, immersive world. Original characters only |

### 12.2 Character jokes (for expressions and idle animations)

| ID | Joke the art should sell |
| --- | --- |
| H1 Croakus | Has ruled for 43 years. Is a toad. Signs every law by sitting on it. Never moves; he blinks only on a max win |
| H2 Ignatia Soot | Can only set water on fire. Banned from every lake, bathhouse and soup kitchen |
| H3 Grimsby | Can only raise things that were never alive. His undead army is furniture; his top general is a chair |
| H4 Old Mossbeard | Asleep since 1402. His beard holds a mushroom town that elected its own mayor |
| H5 Gerald | Wizard of Mild Inconvenience. Knows three spells: one wet sock, a slightly wobbly table, soup a bit too hot |
| L1 to L5 | Labels: Liquid Confidence (mostly gravy); Mana, do not shake, it remembers; Best before 1347; Terms and Conditions of Sorcery, page 1 of 4,000; a rune that says LOL in Old Dwarvish |
| S | The hexbook bites |
| T | Every Hex Toad is a registered voter and a possible Archmage candidate |

### 12.3 Bonus features

- **Royal Sneeze (base game):** on a random base spin Croakus sneezes and fires Fireball (wipes all lows) or Transmute (one low becomes a premium everywhere). Green flash, 2 px shake, then tumbles.
- **Scatter tease (base game):** with 3 Hexbooks showing, the last reels slow, the board dims and the books rattle.
- **Hex Hour trigger:** 4, 5 or 6 Hexbooks give 10, 12 or 15 spins. Books fly to the center, slam together, white flash, cut to the night swamp. 3+ Hexbooks in Hex Hour add 5 spins.
- **Hex Wheel:** every Hex Hour spin opens with one spell:

| Spell | Effect | On screen |
| --- | --- | --- |
| Fireball | Burns every low symbol, gaps tumble in | Giant fireball crosses the board, lows crumble to ash |
| Transmute | One low type becomes one premium everywhere | Purple wave sweeps the reels, symbols flip like cards |
| Toad Storm | 1 to 4 Hex Toads land with 2x to 100x plates | Hex Toads drop from the sky, slap onto cells, plates flip up |
| Dud | Nothing, but the meter still charges | The wand droops and coughs out a sad smoke ring |

- **Hex Toads and the Royal Hoard:** on a win, Hex Toads hop onto the win counter and multiply it. On a dead spin, they hop into the Royal Hoard beside the board and its number ticks up.
- **Backfire Candles, 3 stages:** every dead spin adds 1 charge:

| Stage | Charges | Reward | On screen |
| --- | --- | --- | --- |
| 1. Backfire | 3 | +3 spins; the Royal Hoard total adds to every later winning spin's Hex Toads | Lightning strike, the swamp glows green |
| 2. Toadquake | 6 | +3 spins; board grows to 6x6; Royal Hoard doubles | Heavy shake, a new row of reels erupts from the ground |
| 3. Toadpocalypse | 9 | +3 spins; board grows to 6x7; every Toad Storm drops at least 2 Hex Toads | Sky turns red and it rains toads in the background until the bonus ends |

- **Buy options:** Bribe the King (100x): 10 spins at stage 0. Royal Backfire (300x): 10 spins already at stage 1, Royal Hoard at 5x.

### 12.4 Bonus flow (diagrams/bonus_flow.png)

1. Spell is cast (1 of 4 spells).
2. Board resolves (pays and tumbles).
3. Spin pays? Yes: Hex Toads multiply the win (plus the Royal Hoard after stage 1), then the next spin.
4. No: Hex Toads hop to the Royal Hoard, meter +1.
5. Stage up (at 3, 6 and 9 charges)? Yes: Backfire stage up (+3 spins, Royal Hoard powers up, board grows at 6 and 9), then the next spin. No: next spin, or the bonus ends.

### 12.5 Screen layout (diagrams/screen_layout.png)

The reels own the center; everything that drives the bonus sits right beside them. At 1920x1080 the 6x7 board is 768x896 (128x128 cells).

```
+----------------------------------------------------------------+
| [ LOGO ]           (Hex Wheel)        background note          |
|                  +---------------+          [ ROYAL HOARD ]    |
|                  |               |          [ banked      ]    |
| [ CROAKUS   ]    |  6x5 REELS    |          [ Hex Toads   ]    |
| [ the judge ]    |  grows to 6x7 |          [ BACKFIRE    ]    |
|                  |               |          [ CANDLES     ]    |
|                  +---------------+          [ 9 candles   ]    |
| [Bet] [Balance]        [ CAST ]          [Autoplay] [Buy bonus]|
+----------------------------------------------------------------+
```

- Background: contest hall in the base game, night swamp in the bonus. Keep the reels area calm in both; the foreground layer only frames the edges.
- Portrait mobile: reels stay centered, Croakus and the Hex Wheel move above the board, the Royal Hoard and the meter share one strip below it.

### 12.6 Visual effects and win presentation

| Event | Animation | Length | Sound (orchestral fantasy with comedy stingers) |
| --- | --- | --- | --- |
| Spin | Reels blur with motion streaks | Loop | Soft magical whoosh |
| Hexbook lands | Book slams down, pages flap, 1 px shake | 0.4 s | Low thud and chime |
| 3 Hexbooks showing | Last reels slow, board dims, books rattle | Until stop | Rising arpeggio |
| Hex Hour trigger | Books fly to center, collide, white flash, cut to the swamp | 2.5 s | Fanfare |
| Tumble | Winners burst into sparkles, new symbols drop with squash and bounce | 0.3 s each | Pitch rises per tumble |
| Fireball | Fireball crosses the board, lows crumble to ash | 1.2 s | Deep fiery roar |
| Transmute | Purple wave, symbols flip like cards | 0.8 s | Sparkle run |
| Toad Storm | Hex Toads fall, slap onto cells, plates flip up | 0.3 s per Hex Toad | Croak, higher for bigger plates |
| Dud | Wand droops, sad smoke ring, a meter pip lights | 0.6 s | Deflating sad trombone |
| Hex Toads to Royal Hoard | Hex Toads hop in an arc into the Royal Hoard, splash, number ticks up | 0.5 s | Splash |
| Stage up | Lightning, color grade shift, heavy screen shake, a row of reels erupts | 2 s | Thunder and bass drop |
| Big wins | Big Hex, Mega Hex, Epic Hex, CROAKMANCER: each tier adds more falling toads, coins and light rays | 3 to 8 s | Layered jingle per tier |
| Max win | Croakus finally blinks. Gold flash, banner: All Hail the Croakmancer | 6 s | Full theme |

Tricks that make it look expensive: glow layers as additive bloom; Spine physics on beards, robes and flames; 5-layer parallax with particles, light shafts and fog; color grading per stage (green at stage 1, red at stage 3); camera punch-ins on big moments; idle life on every premium.

### 12.7 Base slot template (diagrams/base_template.png)

Every slot is a game pack plugged into one shared base template, so menus, buy screens and win presentation are built once to a premium standard.

| Template component | What it must do | Quality bar |
| --- | --- | --- |
| Reel engine | Any grid size, rows that grow mid-round, tumbles, anticipation | 60 fps on a mid-range phone |
| Book player | Plays a round's events in order, hands each to the game's handler | No game logic in the frontend |
| Buy bonus menu | One card per buy mode, built from the bet modes in the math config | Animated cards, clear cost, confirm step |
| UI bar and settings | Bet, balance, spin, turbo, autoplay, sound, reduced motion | Same layout every game, only the skin changes |
| Paytable and rules | Generated from the math config | No hand-typed numbers |
| Win presentation | Highlights, roll-ups, big win tiers with per-game names and art | Celebrations only when the win beats the bet |
| Intro and loading | Branded loader, feature intro slides | Assets load per scene |
| Layout | Landscape desktop and portrait mobile, safe areas | Layout slots, no hard-coded positions |
| Text and currency | Localization keys, currency from the RGS | No text baked into images |

Each game pack brings: math output, theme tokens (palette, fonts, skins, sounds), symbol art, handlers for its own events, big win names and art, intro slides, buy card art and preview loops.

Menu rules that affect your art: the buy menu is a full-screen overlay with one big card per mode and a 3 to 5 second looping preview of the feature (B1 loops Toad Storm, B2 loops the stage 1 lightning); every panel, button and card is a 9-slice; one motion language for all panels. Glow layers are rendered by the engine as additive bloom, so keep them separate files. Spine animations play through the official spine-pixi-v8 runtime.

### 12.8 Math (not your job, for context)

Every bonus outcome is pre-computed in Stake Engine's math SDK and stored in a book; the frontend only animates events (spellCast, toadDrop, toadToPond, meterCharge, stage up). The Royal Hoard and the meter live inside one round. Board growth needs separate reel strips for 6x5, 6x6 and 6x7. Tuning targets: about 1 in 2 bonuses reach stage 1, 1 in 6 stage 2, 1 in 25 stage 3, so stage 3 art should feel like a rare event.

### 12.9 Compliance that affects art

- Original characters only; no parody of a specific franchise.
- Every character clearly adult.
- No Stake or Kick branding.
- Nothing offensive, explicit or in poor taste.
- Win banners and celebrations only for wins bigger than the bet.
- Paid Midjourney plan (Pro or Mega if the company grosses over $1,000,000 a year).
- Real hand edits on every asset (purely AI-generated images are not copyrightable in the US).
