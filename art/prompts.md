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

## Phase 3: premiums H2 to H5

Approval: the user approved H1 with "Si continua" (no notes).

Source: `art/_src/premiums.py` (H2 to H5, each a function of the idle frame). Same direction,
lighting and palette as H1. New derived materials on existing ramps (no new colors): `wetred`
(darker robe), `embersteam` (warm steam on the beige ramp), `raincloud` (grey cloud), `bone`.

- **H2 Ignatia Soot:** robe redrawn narrow at the shoulders and flared and heavy at the hem, darker
  wet red with short sheen streaks (dotted sheen read as a knit pattern), bony hanging hand, three
  dancing flame tongues, firelight tinting the robe and face from below, steam as one curling column
  that rises out of the flames (separate puffs read as popcorn, then as crackers).
- **H3 Grimsby:** bony hand redrawn as palm plus fanned fingers (read as a ball, then a fork), green
  eye light radius cut from 13 to 9 px so the face is not ringed in green, chair face tint reduced.
- **H4 Old Mossbeard:** nest redrawn as a round bowl with stray twigs (the first version read as a
  T-bar, the second as a rake), bird visible in the base frame, 2 px lit windows, moss texture marks.
- **H5 Gerald:** taller wizard hat with a drooping tip and band (read as a funnel), puffier grey
  raincloud with a darker underside (read as a dish), cloud shadow and a wet shine on the right shoe.

Idles (brief section 6, 12 fps):
- H2, 8 frames: flame tips on sine offsets, embers on frames 1, 2, 5, 6, steam column climbing one
  puff spacing per loop, drips from the hem and sleeve, fire light flicker +-6 percent. Verified
  seamless by script: frame 8 renders byte-identical to frame 0.
- H3, 8 frames: chair face slides 0 to 2 px toward Grimsby and back, beard tip sways +-1 px, eye glow
  strength pulses 0.28 to 0.38 (brighter eye step at the peak), spell wisp bobs.
- H4, 8 frames: beard lower half rises up to 2 px with the snore and the houses ride it, one window
  goes dark on frames 1, 3, 5, 7, the snore bubble grows and pops, the bird ducks on frames 2 to 4,
  the mayor's banner flutters.
- H5, 6 frames: rain on a 3-frame cycle with splashes, upper body shifts 1 px on frames 2 to 4 while
  the feet stay planted.

Review passes (vision, 8x per symbol, then the idle strips and the 1x lineup): 3 passes, issues
listed above. Renderer fix: tinted light spill no longer goes into the glow mask (only painted
light sources do); H3 glow went from 82 to 17 px.

## Direction change: grotesque dark comedy (after phase 3)

User request: darker and weirder. Grotesque dark comedy with unsettling, uncanny realism: exaggerated
anatomy, saggy wrinkled skin, veins, wet glistening details, bloodshot bulging eyes with tiny pupils,
crooked teeth, sweaty sheen, stiff awkward poses, everything slightly wrong. Muted sickly greens,
bruise purples, dirty yellows, deep shadows; magic glows stay saturated. Limits: no blood, gore,
wounds or explicit content; characters clearly adult; no artist names in prompts.

Style block from now on (section 3 block plus the user's additions):

```
high-detail modern pixel art, 16-bit and 32-bit era craft, hand-placed pixels, hue-shifted shading with rich color ramps, selective colored outlines, dramatic cinematic lighting, warm key light from the top left, cool rim light, atmospheric, crisp square pixels, readable silhouette, grotesque dark comedy, uncanny unsettling realism, wrinkled saggy skin, veiny glistening details, bloodshot bulging eyes, crooked teeth, sickly muted palette, deep shadows
```

Shared suffix (for any generator use): `--stylize 150 --sref ANCHOR_URL --no blur, soft focus, brush
strokes, 3d render, photo, text, watermark, smooth gradients, chibi, cute, clean, heroic`

The art itself is still painted in code (`art/_src/grotesque.py`); the block above is the written
target each symbol is checked against.

Archive: every cinematic asset (H1 to H5 symbols, glows, idles, the H1 mockup and the cinematic
palette as `palette_cinematic.hex`) moved to `art/_archive_cinematic/`, untouched.

Palette (the one-time change the user allowed, overrides the checkpoint 1 lock): new
`art/_anchor/palette.hex`, 64 colors, 13 hue-shifted ramps, shown in `palette_ramps_grotesque.png`.
ink darker (top 0.26), neutrals turned sickly grey-green (hue 88), toad skin dirty olive-brown,
velvet became bruise purple, skin sallow with bruised shadows, moss sickly green, beige dirty yellow,
water murky; fire, spell green and gold stay saturated.

Style: ambient 0.16 (from 0.26) for deeper shadows, diffuse 1.0, vertical falloff 0.16, rim one step
darker.

### H1 Archmage Croaksworth (grotesque)

Prompt text: `detailed pixel art slot game symbol, a fat ordinary toad slumped stiffly on a stained
sagging bruise-purple cushion, saggy wrinkled skin rolls, purple veins, sweaty glistening warts, one
bulging bloodshot eye with a pinprick pupil and a blank stare, a flat mouth with crooked human teeth
and a glistening drool string, a dented tarnished gold crown slipping over the other eye which bulges
out under the band, a sweat-stained red sash with a tarnished medal, thin spindly front legs with
knobby knuckles and long splayed fingers, warm key light from the top left, cool rim light, the green
crown jewel glows, [style block], three-quarter view, centered, full body, plain solid dark navy
background`

Hand pass: 9x9 eye stamp (yellowed white on the mid step, veins running to a 3 px gold iris, 1 px
pupil, catchlight, sagging lower lid and bruised bag), crooked teeth, drool string, eight warts
(pale tip, lit side, shadow pixel), sheen strokes on the lit side only, drooping rolls and jowl,
veins, dented crown with a bent spike, the second eye bulging under the band.
Idle (6 frames, unchanged rule): the dewlap sags 0 to 2 px and back; a glint runs across the crown.
Review passes (vision at 8x): 1) the eye read as a die (white square with dots), the crown sat above
the head, scattered white speckles; 2) veins invisible on olive skin (one step lighter), crown still
2 px high. All fixed.

### H2 Ignatia Soot (grotesque)

Prompt text: `detailed pixel art slot game symbol, a tall gaunt elderly woman pyromancer stiffly
hunched forward, long veiny neck with tendons, saggy jowls and deep wrinkles, huge bulging bloodshot
eyes with pinprick pupils, a hooked nose with a wart, a wide grin of crooked gapped teeth, stringy grey
hair and an unravelling bun with wet strands stuck to her face, sweat glistening, a soaked clinging
crimson robe dripping water, one long rigid arm holding out a wooden bucket of water burning with
bright saturated orange flames, the fire lights her face and robe from below, steam rising,
[style block], three-quarter view, centered, full body, plain solid dark navy background`

Hand pass: elongated head with long chin, hooked nose with a wart, two bulging bloodshot eyes,
crooked gapped grin with dark gums, cheek, jowl and forehead wrinkles, tendons and a vein on the
neck, knobby long-fingered hand, hunched back, stringy hair strands, three wet sheen streaks,
firelight under-lighting on the chin.
Idle (8 frames): flames dance, steam column rises, drips fall, pupils twitch sideways (1 px).
Script check: frame 8 renders identical to frame 0; all 8 frames distinct.
Review passes (vision at 8x): 1) white eye whites read as googly eyes, solid grey hair read as a
helmet, robe sheen read as stripes, steam too big; 2) acceptable, robe silhouette still simple.

## Character restart, step 1 (grotesque horror-comedy, head-and-shoulders busts)

User request: scrap all character art, restart with the grotesque horror-comedy look (skill
`grotesque-pixel-art`, rules 1 to 8), busts instead of full bodies, step 1 only: H1 at mild, strong
and extreme plus H2 at the strongest level, scored against the rules, then stop.
Archive: every earlier H1 to H5 attempt (cinematic set, first grotesque set, their scripts and
palettes) moved to `art/_v2_rejected/`, untouched. No S or T art existed yet.

The user later asked to take inspiration from a named horror-parody animator. Per the skill's rule,
no artist is named in prompts, code or metadata and no artwork is used as a reference; only the
general principles the skill lists were applied (cartoon base with hyper-rendered skin, bloodshot
eyes, peeled-back grins, saliva, harsh light).

Style block: `grotesque horror comedy character portrait, cartoon character rendered with disturbing
realism, wrinkled sallow skin, visible veins, bloodshot bulging eyes with tiny pupils, crooked yellow
teeth and gums, sweaty wet sheen, uncanny stare, sickly muted palette, deep shadows, high-detail pixel
art, crisp square pixels, 64x64 head and shoulders bust`. `--no cute, clean, heroic, chibi, blood,
gore, wounds, blurry, anti-aliased, smooth gradients, full body`.

Palette rebuilt (overrides the lock): `art/_anchor/palette.hex`, 56 colors in 12 ramps built around
the user's anchors (bile #5A6332 #7B8442, bruise #4A354F #6E4B6B, nicotine #B89F5D #D4BE7A, liver
#6E3535 #8F4747, shadow #18141A), plus jaundiced human skin, sickly grey, wood, murky water; gold,
spell green and fire saturated. 8 slots left free for lows, specials and backgrounds.

Source: `art/_src/busts_step1.py`. Tiers change eye size, bag layers, vein count, folds, warts,
sweat, mottling, pores, throat sag, mouth (closed smirk, grin, slack jaw with two rows) and saliva
strings. Face kit drawn per pixel: hand-shaded sclera, red bloodshot rim (strong and up), veins,
gold iris ring with a 1 px pupil looking up and past the viewer, catchlight, red sagging lower lid,
stacked bruise crescents, crow's feet, folds as dark line plus lit line, separate crooked teeth with
stained gumlines, wet gums, drool and saliva strings, sweat beads with trails, gloss on the lit side.

Review passes (vision on the sheet and at 8x): 1) eyes were pale discs ringed like glasses, mouths
read as barcodes; 2) eyes still weak, horizontal stripes on H2's face; 3) vein clusters between the
toad's eyes, H2's neck a straight pole, steam read as arrows; 4) inspiration pass (red rims, crow's
feet, saliva strings, separated teeth, harsher light).

Self-audit (1 to 10, my scores):

| Variant | R1 face | R2 skin | R3 eyes | R4 mouth | R5 warp | R6 dissonance | R7 palette | R8 limits | Weakest point |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 mild | 5 | 5 | 6 | 6 | 4 | 7 | 8 | 10 | reads as a creepy but normal toad; no feature pushed |
| H1 strong | 6 | 6 | 7 | 8 | 6 | 8 | 8 | 10 | pores and mottling vanish at 1x |
| H1 extreme | 7 | 7 | 8 | 9 | 7 | 7 | 8 | 10 | slack-jaw grin reads more manic than proud; busy between the eyes |
| H2 extreme | 6 | 6 | 7 | 7 | 8 | 8 | 8 | 10 | face skin flatter than the toad's; hair reads as a grey cap |
