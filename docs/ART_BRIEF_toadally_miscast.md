# Art brief: Toadally Miscast (8-bit wizard slot)

You are the art agent for a slot game called Toadally Miscast. Your job is to produce every visual asset listed in section 5, cleaned up to real pixel art, named and organized as in section 8, with a prompt log. Never use em dashes in anything you write.

## How this brief is used

- This file is the master brief. Keep it loaded as your reference for the whole project. It is never repeated in later messages.
- The work runs in 9 phases, 0 to 8 (section 11). Phase 0 sets up the private repos (section 0b) before any art. The user sends one short phase prompt at a time. Do only that phase, then stop and wait.
- Between phases the user sends feedback (for example "H3's chair needs bigger eyes"). Apply it to the named assets before starting the next phase, and log the change in prompts.md.
- Never start a phase on your own, never merge phases, and never redo an approved asset unless the user asks.
- At the start of every phase, reread sections 2, 3 and 9 so the rules stay fresh.
- Sections 0 to 11 are your instructions. Section 12 is the full game design (bonus, screen layout, effects, base template, math, compliance) so your art fits how the game actually plays. It is context, not extra tasks: only build what the phase prompts ask for.
- The `diagrams/` folder next to this file holds 3 images: `bonus_flow.png`, `screen_layout.png` and `base_template.png`. Look at them before phase 1. Each one is also described in text in section 12.

## 0. Load your skills first (mandatory)

Before doing anything else:

1. List every skill available to you.
2. Load every skill that relates to any of these: image generation, Midjourney or prompt writing, pixel art, image editing, background removal, sprite sheets or animation, palettes, file conversion, image QA.
3. If a skill named `pixel-slot-art-prompts` exists, it is the authority on how to write prompts. Follow it for every prompt. Section 3 of this brief is a copy of its rules in case it is missing.
4. For every later step, check whether a loaded skill covers it and use that skill instead of improvising.
5. Priority when things conflict: this brief wins on sizes, file names, asset list and content rules; the skill wins on prompt wording and technique.

If you cannot run Midjourney (or another image generator) yourself, write the prompts, give them to the user, and continue from the images they send back.

## 0b. Save everything to private repos on the hyphaemind org (before any art)

Before making any asset, set up version control so nothing about the slots lives only on one machine.

1. **Check access.** Confirm you can create repos in the `hyphaemind` GitHub org (for example with `gh`). If you cannot, stop and tell the user.
2. **Inventory.** List every slot-related repo, folder and file you can see: the existing slot engine and base template, math, frontend, docs, briefs, art. Show the list to the user.
3. **Create these repos, all private:**

| Repo | Holds |
| --- | --- |
| `hyphaemind/toadally-miscast` | This game: `docs/` (this brief, `diagrams/`, concept doc exports), `art/` (section 8), `math/`, `frontend/` |
| `hyphaemind/slot-template` | The shared base template every slot plugs into (section 12.7) |
| `hyphaemind/slot-studio` | Cross-game material: skills such as `pixel-slot-art-prompts`, briefs, design system notes, an index of all slot repos |

4. **Verify private.** After creating each repo, check its visibility (for example `gh repo view hyphaemind/<name> --json visibility`). It must say PRIVATE. If any repo is public, stop and tell the user immediately.
5. **Existing work.** Never delete, rename, transfer or change the visibility of an existing repo. If the user's existing engine or template repo lives outside the org, ask whether to import it (keeping its git history) into `slot-template` before doing it. If a repo with one of the names above already exists, do not overwrite it; ask.
6. **Large files.** Use Git LFS for images and art sources (`*.png`, `*.psd`, `*.aseprite`, `*.gif`, `*.wav`, `*.ogg`). If LFS is unavailable, ask before committing art.
7. **Secrets.** Add a `.gitignore` that excludes `.env`, API keys, tokens and credentials. Never commit Midjourney, GitHub or any other credentials.
8. **Commit as you go.** Commit and push at the end of every phase with a message like `Phase 3: premiums H2 to H5`. Never leave approved work uncommitted.

## 1. The game in one paragraph

Pixeldorf is a kingdom inside a cursed 8-bit game cartridge, ruled for 43 years by Archmage Croaksworth, who turned out to be an ordinary toad. Every spell now accidentally makes toads. In the bonus, a spell wheel casts Fireball, Polymorph, Toad Rain or Fizzle each spin; Toads carry multipliers; dead spins bank Toads in the Pond and charge a 3-stage Miscast Meter that grows the board from 6x5 to 6x7. Tone: deadpan absurd comedy, bright and readable, premium-looking retro.

## 2. Art direction (non-negotiable)

| Rule | Value |
| --- | --- |
| Native canvas | 640x360 pixels, shown at exactly 3x (1920x1080) |
| Symbol cell | 40x40 native pixels. Premiums fill up to 40x40. Lows are 32x32 art centered in the 40x40 cell |
| Board | 6x5 base (240x200 native), grows to 6x7 (240x280) in the bonus |
| Palette | One 32-color palette for the whole game (see checkpoint 1). Every pixel is a palette color |
| Outline | 1 px dark outline on every symbol and UI sprite; no outline on backgrounds |
| Light | Always from the top left |
| Shading | Flat color plus 1 or 2 shade steps; dithering instead of gradients |
| Anti-aliasing | None |
| Color coding | Each premium owns one robe color, reused in its win effects |
| Animation | Idle loops 4 to 6 frames, win loops 8 to 12 frames, 10 to 12 fps |
| Text | Never inside images. All words and numbers are added by the game engine |

Readability test: at 1x (40x40) on a phone, the five premiums must be told apart by silhouette and main color alone.

## 3. Prompt rules (copy of the pixel-slot-art-prompts skill)

Prompt order, always:

1. Asset phrase, for example `8-bit pixel art slot machine symbol`.
2. One subject with concrete visual details only (no backstory).
3. Style block: `NES era retro game sprite, limited palette, 1 pixel dark outline, flat shading, crisp square pixels`.
4. Framing: `centered, full body` for symbols; `no characters` for backgrounds.
5. Background: `plain solid dark navy background` for anything that needs a cutout.
6. Parameters last.

Shared Midjourney suffix (V8.2 is the current default):

```
--raw --stylize 50 --sref ANCHOR_URL --no gradient, blur, text, watermark, 3d render, smooth shading, anti-aliasing
```

Character consistency on V8: use the Edit Model with up to 4 reference images of the approved symbol. `--oref` works only on V7. `--cref` is not supported on V7 or V8. Seeds give near matches, not exact ones. Check docs.midjourney.com if a parameter's support is in doubt.

Other generators: keep the same prompt text, map aspect ratio, negative prompt, style reference and seed to that tool's fields, and drop anything it lacks.

Content rules (hard):

- Every character reads clearly as an adult: beards, wrinkles, tall proportions. Never chibi or child-like (Stake Engine rejects this).
- No franchise names, existing characters, console brands or living artists in prompts.
- No Stake or Kick branding.
- Nothing explicit, gory or in poor taste.

## 4. Characters and symbols

| ID | Name | Main color | Visual description for prompts |
| --- | --- | --- | --- |
| H1 | Archmage Croaksworth | Brown and gold | an ordinary brown toad with a blank stare, a gold crown slipping over one eye, a red official sash, sitting on a velvet cushion |
| H2 | Ignatia Soot | Red | a tall elderly woman pyromancer in a soaking wet red robe, grey hair bun, holding a wooden bucket of water that is on fire, clouds of steam |
| H3 | Grimsby the Necromancer | Black and green | a gaunt old necromancer in a black hood with glowing green eyes, standing beside an old wooden chair that also has glowing green eyes |
| H4 | Old Mossbeard | Moss green and grey | an ancient sleeping druid with an enormous grey beard full of tiny mushroom houses with glowing windows, eyes closed, mossy green robe |
| H5 | Gerald, Wizard of Mild Inconvenience | Beige | a polite middle-aged wizard in a beige cardigan over a plain robe, small wand, a tiny raincloud raining on his own shoe |
| L1 | Red potion | Red | a round red potion flask with a cork |
| L2 | Blue potion | Blue | a tall blue potion flask with one bubble shaped like an eye |
| L3 | Green potion | Green | a square green potion bottle with a skull sticker |
| L4 | Scroll | Cream | a half unrolled parchment scroll |
| L5 | Rune stone | Grey and cyan | a grey rune stone with a glowing cyan rune |
| S | Spellbook (scatter) | Purple and gold | a thick ancient spellbook with small sharp teeth along the cover edge, bookmarks sticking out, small flames on one corner, gold clasp |
| T | Toad (bonus multiplier) | Bright green | a small cheerful green toad holding up a blank wooden sign with both hands |

## 5. Asset list

Native size is the final 1x size after cleanup. MJ aspect is the `--ar` to generate at.

| Asset ID | What | Native size | MJ aspect | Notes |
| --- | --- | --- | --- | --- |
| A00 | Style anchor: lineup of the 4 wizards and Croaksworth | reference only | 16:9 | No --sref on this one; its URL becomes ANCHOR_URL |
| H1 to H5 | Premium symbols | 40x40 | 1:1 | One generation per symbol |
| L1 to L5 | Low symbols | 32x32 in a 40x40 cell | 5:1 | One sprite sheet with all 5 so they match |
| S | Scatter symbol | 40x40 | 1:1 | |
| T | Toad symbol | 40x40 | 1:1 | Sign stays blank; the engine draws 2x to 100x on it |
| BG1 | Base background: cluttered wizard tower contest hall, stone arches, banners, judges table, floating candles, night sky in tall windows | 640x360 | 16:9 | Keep the center 260x220 calm so the reels read |
| BG2a, BG2b, BG2c | Bonus background as 3 parallax layers: sky with moon, far crooked tower silhouette, near swamp with giant lily pads and fireflies | 640x360 each | 16:9 | Generate the full scene, then split into layers with transparency |
| BG2-red | Stage 3 variant of the bonus sky: red sky | 640x360 | 16:9 | Palette swap of BG2a is fine |
| F1 | Reel frame: seamless mossy grey stone brick tile | 16x16 | 1:1 with --tile | Must tile with no seams |
| W1 | Spell wheel: round, 4 segments, wooden rim with gold rivets, front view | 72x72 | 1:1 | Plus 4 segment icons, 16x16 each: fireball, purple swirl, toad, smoke puff |
| P1 | Pond panel: small stone pond basin with water, front view | 9-slice, 24x24 source with 8 px corners | 1:1 | Water area flat for the number overlay |
| M1 | Miscast Meter pip: two states, empty and charged (glowing green) | 6x10 each | 1:1 | Plus a 9-slice meter frame like P1 |
| U1 | UI panel 9-slice: ornate symmetric stone and gold border, flat center | 24x24 source, 8 px corners | 1:1 | Used by every menu |
| U2 | Button 9-slice: normal, hover, pressed states | 48x16 each | 3:1 | Pressed state shifts 1 px down |
| B1 | Buy card art: Bribe the Toad (100x). Toads raining down onto the reels | 96x144 | 2:3 | Top third empty for the title |
| B2 | Buy card art: Super Miscast (300x). Lightning striking a glowing swamp | 96x144 | 2:3 | Top third empty for the title |
| G1 | Logo emblem: a crowned toad sitting on two crossed magic wands, empty gold banner below | 120x120 | 1:1 | No lettering; title is hand-pixeled later |
| G2 | Big win banner frame, no text | 9-slice, 32x32 source | 4:1 | 4 tiers by palette swap: copper, silver, gold, rainbow cycling |
| G3 | Loading screen: a plain grey retro game cartridge on a wooden table, green magic light and smoke leaking out | 640x360 | 16:9 | No console branding |
| X1 to X6 | VFX keyframes: fireball (48x48), purple polymorph wave (40x40), sad smoke ring (32x32), lightning bolt (64x180), splash (32x32), pixel dust burst (16x16) | as listed | 1:1 | One keyframe each; see section 6 for frames |

## 6. Animation

Generators cannot make consistent animation frames. For each animation, use your animation or sprite skill if you have one; otherwise deliver the keyframe plus a frame list for a human animator.

| Animation | Frames | Notes |
| --- | --- | --- |
| H1 idle | 4 | Does absolutely nothing; one blink every few loops is the joke, save the real blink for max win |
| H2 idle | 6 | Bucket flames flicker, steam rises |
| H3 idle | 6 | The chair slowly turns its head |
| H4 idle | 6 | Mushroom house windows blink, beard rises with snoring |
| H5 idle | 4 | Raincloud drips on his shoe |
| Win loops H1 to H5, S, T | 8 to 12 each | Bigger, brighter version of the idle |
| X1 fireball | 8 | Crosses the board left to right |
| X2 polymorph | 6 | Wave sweeps one cell |
| X3 smoke ring | 6 | Rises and fades by dithering |
| X4 lightning | 4 | Plus 1 full-screen white flash frame |
| X5 splash | 6 | Toad landing in the Pond |
| X6 pixel dust | 4 | Symbol pop on a win |

## 7. Cleanup pipeline (every asset)

1. Remove the background; save RGBA PNG.
2. Crop to the subject with a small margin.
3. Snap to the native size and the locked palette with no dithering and a hard alpha (script below).
4. Hand-fix outline, eyes, silhouette and stray pixels (Aseprite, LibreSprite or Pixelorama, or your pixel editing skill). Real hand edits are required on every asset: purely AI-generated images are not copyrightable in the US.
5. Check: every pixel is a palette color, outline is 1 px, light comes from the top left, nothing is blurry.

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

def pixelize(src, dst, size, palette, scale=3):
    w, h = size
    img = Image.open(src).convert("RGBA")
    small = img.resize((w, h), Image.Resampling.BOX)
    alpha = small.getchannel("A").point(lambda a: 255 if a > 127 else 0)
    rgb = small.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    out.save(dst.replace(".png", "_1x.png"))
    out.resize((w * scale, h * scale), Image.Resampling.NEAREST).save(dst)

# pal = make_palette(["#....", ...])  # the 32 locked colors
# pixelize("h1_raw.png", "symbols/H1_croaksworth.png", (40, 40), pal)
# pixelize("bg1_raw.png", "backgrounds/BG1_contest_hall.png", (640, 360), pal)
```

Tested on Pillow 12.3.

## 8. Folder structure and naming

All of this lives at the root of the private repo `hyphaemind/toadally-miscast` (section 0b).

```
art/
  _anchor/        A00_style_anchor.png, palette.hex, palette_preview.png
  symbols/        H1_croaksworth_1x.png, H1_croaksworth.png (3x), ... T_toad_1x.png
  backgrounds/    BG1_contest_hall_1x.png, BG2a_sky_1x.png, ...
  ui/             F1_stone_tile_1x.png, W1_spell_wheel_1x.png, P1_pond_9slice_1x.png, ...
  buy_cards/      B1_bribe_the_toad_1x.png, B2_super_miscast_1x.png
  branding/       G1_logo_emblem_1x.png, G2_banner_9slice_1x.png, G3_loading_1x.png
  vfx/            X1_fireball_key_1x.png, ...
  animations/     H1_idle_sheet_1x.png (horizontal strip, 1 row) ...
  _raw/           every untouched generator output, never deleted
  prompts.md      one entry per asset: ID, full prompt, parameters, seed, which of the 4 results was picked, what was hand-edited
  qa_report.md    pass or fail per asset against section 9
```

1x files are the masters the game uses. 3x files are previews only.

## 9. QA checklist per asset

- [ ] Correct native size
- [ ] Only palette colors, no anti-aliasing
- [ ] 1 px dark outline (sprites), light from the top left
- [ ] Reads at 1x on a phone screen
- [ ] Character clearly adult
- [ ] No text, logos or brands in the image
- [ ] Matches the style anchor next to the other approved assets
- [ ] Hand edits logged in prompts.md

## 10. Checkpoints: stop and get approval

1. **Palette and style anchor.** Generate A00. Propose 3 candidate 32-color palettes (from Lospec), show A00 quantized to each, and wait for the user to pick one palette and approve the anchor.
2. **First symbol.** Finish H1 completely (generate, clean, hand-fix, idle animation if you can) and wait for approval. This locks the quality bar.
3. **Each batch.** After premiums, after lows and specials, after backgrounds, after UI, and after VFX: show a contact sheet of the batch at 1x and 3x and wait for approval before the next batch.

Never skip a checkpoint, and never change the palette after checkpoint 1.

## 11. Phase prompts (the user pastes these one at a time)

Every art phase ends the same way: show a contact sheet of that phase's assets at 1x and 3x, list anything you are unsure about, update prompts.md and qa_report.md, commit and push to `hyphaemind/toadally-miscast`, then stop and wait.

**Phase 0: skills and private repos**

```
Load your skills (section 0 of the master brief) and tell me which ones you loaded. Read the whole brief and look at the diagrams folder. Then do section 0b: check access to the hyphaemind GitHub org, show me an inventory of every slot-related repo and folder you can see, create the 3 private repos, verify each one is PRIVATE, set up Git LFS and .gitignore, and commit this brief and the diagrams folder into toadally-miscast/docs/. Do not import existing code yet; wait for my go-ahead on the inventory. Stop.
```

**Phase 1: style anchor and palette**

```
Repos are set up [plus which existing repos to import, if any]. Confirm your skills are still loaded. Do checkpoint 1 only: generate the style anchor A00, then propose 3 candidate 32-color palettes from Lospec with A00 quantized to each. Do not make any other asset. Stop and wait for my pick.
```

**Phase 2: first symbol (sets the quality bar)**

```
Palette [NAME] and anchor [A00 version] are approved. Lock the palette in art/_anchor/palette.hex. Make H1 Archmage Croaksworth fully finished: generate, clean up, hand-fix, and the 4-frame idle animation. Run the section 9 QA on it. Stop and wait for approval.
```

**Phase 3: the other premiums**

```
H1 is approved [plus any notes]. Make H2 to H5 to the same standard as H1, including idle animations from section 6. Use H1 and A00 as references for consistency. Stop and wait.
```

**Phase 4: lows and specials**

```
H2 to H5 are approved [plus any notes]. Make L1 to L5 as one sprite sheet, then S (Spellbook) and T (Toad). Make the win loops for H1 to H5, S and T. Stop and wait.
```

**Phase 5: backgrounds**

```
Phase 4 is approved [plus any notes]. Make BG1, the bonus background split into BG2a, BG2b and BG2c with transparency, the stage 3 red sky BG2-red, and the loading screen G3. Check that the reels area of BG1 stays calm. Stop and wait.
```

**Phase 6: UI, buy cards and branding**

```
Phase 5 is approved [plus any notes]. Make F1, W1 with its 4 segment icons, P1, M1 with both pip states, U1, U2 in all 3 states, B1, B2, G1 and G2 with its 4 tier palette swaps. Show the 9-slice pieces stretched to 3 different sizes to prove they slice cleanly. Stop and wait.
```

**Phase 7: effects and animations**

```
Phase 6 is approved [plus any notes]. Make the VFX keyframes X1 to X6 and their animations from section 6. If you cannot animate, deliver keyframes plus a frame list for a human animator. Stop and wait.
```

**Phase 8: final QA and handoff**

```
Phase 7 is approved [plus any notes]. Run the section 9 QA on every asset, fix anything that fails, and confirm the folder structure in section 8 is complete. Deliver: the final qa_report.md, the complete prompts.md, one contact sheet of the full game at 1x, and a list of anything still missing or flagged.
```

## 12. Full game design reference (context)

This is the complete game design from the concept doc, so your art matches how the game plays. Prompt rules and cleanup are already in sections 3 and 7 and are not repeated here.

### 12.1 Concept at a glance

| Item | Value |
| --- | --- |
| Working title | Toadally Miscast |
| Setting | Pixeldorf, a kingdom inside a cursed 8-bit cartridge, ruled for 43 years by a toad nobody noticed was a toad. Every spell now makes toads |
| Grid | 6x5 scatter pays (8+ anywhere) with tumbles; grows to 6x6 and 6x7 in the bonus |
| Hook | The Miscast Meter: dead spins in free spins charge a 3-stage meter that grows the board and powers up the Toads |
| Target RTP | 96.2% across all modes (to be confirmed) |
| Max win | 10,000x bet |
| Volatility | High |
| Bet modes | Base 1x, Bribe the Toad 100x, Super Miscast 300x |
| Tone | Deadpan absurd comedy. Original characters only |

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

- **Archmage Sneeze (base game):** on a random base spin Croaksworth sneezes and fires Fireball (wipes all lows) or Polymorph (one low becomes a premium everywhere). Green palette flash, 2 px shake, then tumbles.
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

The reels own the center; everything that drives the bonus sits right beside them.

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

- Background: contest hall in the base game, night swamp in the bonus. Keep the reels area calm in both.
- Portrait mobile: reels stay centered, Croaksworth and the spell wheel move above the board, the Pond and the meter share one strip below it.

### 12.6 Visual effects and win presentation

| Event | Animation | Length | Sound (chiptune) |
| --- | --- | --- | --- |
| Spin | Reels blur with a 2-frame motion smear | Loop | Short square-wave whoosh |
| Spellbook lands | Book slams down, pages flap, 1 px shake | 0.4 s | Low thud and chime |
| 3 Spellbooks showing | Last reels slow, board dims, books rattle | Until stop | Rising arpeggio |
| Free spins trigger | Books fly to center, collide, white flash, cut to the swamp | 2.5 s | Fanfare |
| Tumble | Winners burst into 4-frame pixel dust, new symbols drop with a 1 px bounce | 0.3 s each | Pitch rises per tumble |
| Fireball | Fireball crosses the board, lows crumble to ash | 1.2 s | Noise-channel roar |
| Polymorph | Purple wave, symbols flip like cards | 0.8 s | Sparkle run |
| Toad Rain | Toads fall, slap onto cells, plates flip up | 0.3 s per Toad | Croak, higher for bigger plates |
| Fizzle | Wand droops, sad smoke ring, a meter pip lights | 0.6 s | Deflating chiptune trombone |
| Toads to Pond | Toads hop in an arc into the Pond, splash, number ticks up | 0.5 s | Splash |
| Stage up | Lightning, palette shift, 4 px shake, a row of reels erupts | 2 s | Thunder and bass drop |
| Big wins | Mildly Magical, Concerning, Alert the Council, TOADALLY: each tier adds more falling toads and color cycling | 3 to 8 s | Layered jingle per tier |
| Max win | Croaksworth finally blinks. Gold flash, banner: You Are Now Legally a Toad | 6 s | Full theme |

Retro tricks that look expensive: color cycling for water, fire and magic glows; whole-pixel shake (1 to 4 native px); 3 parallax layers in the swamp; dithered wipes instead of fades; idle life on every premium; an optional CRT scanline filter, off by default.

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

Menu rules that affect your art: the buy menu is a full-screen overlay with one big card per mode and a 3 to 5 second looping preview of the feature (B1 loops Toad Rain, B2 loops the stage 1 lightning); every panel, button and card is a 9-slice sprite; one motion language for all panels; pixel mode means nearest filtering, integer scaling and pixel fonts.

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
