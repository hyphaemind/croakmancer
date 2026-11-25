# QA report (brief v3)

## Checkpoint 1: style frames (reference only, not shipped)

| Item | SF-A | SF-B | SF-C |
| --- | --- | --- | --- |
| Frame size 1920x1080, phone preview 640x360 | pass | pass | pass |
| Thumbnail test at phone size | strongest | pass | pass |
| One light direction, rim light | pass | pass | pass |
| No AI artifacts on H1 | pass | eyes read closed | pass |
| No text or letter-like glyphs | banner marks in BG | pass | rune is a letter R; banner runes |
| Symbol colors distinct | pass | pass | pass |
| Brief details on H1 (crown over one eye, blank stare) | pass | partial | pass |

Background removal: navy halos removed by the border flood fill; the blue rim glow painted into the
raw images still reads slightly translucent at the toad's lower sides. Proper cutouts with clean
alpha are part of the phase 2 pipeline (brief section 7, steps 3 and 4).

## Phase 2: H1 King Croakus the Unblinking

| Section 9 item | Result |
| --- | --- |
| Sizes: 1x 128, 2x master 256, layered source | pass (script): 128x128, 256x256, PSD 1024x1024 with 7 layers (opened with psd-tools) |
| Thumbnail test and half-second read at 128 | pass in the 1920x1080 mockup: brown toad, gold crown and frame, red sash |
| One light direction, rim light, glows | pass: key top left, cyan rim; glow layer for crown and gems |
| No AI artifacts | pass on review: hands not visible, eye repainted; frame ornaments symmetric |
| Clean alpha, no halos | pass: border flood-fill key, corners fully transparent; the cyan rim is painted art, not a halo |
| Color distinct from other symbols | pass against the SF-C lows (red, blue, cyan, purple) |
| Adult and appealing | n/a for a toad; dignified, not baby-like |
| Rig-ready layers | pass: base, crown, eye, two eyelid states, glint, glow; no hidden areas needed (RIG_PLAN.md) |
| Glow layer | pass |
| No text or logos | pass on H1; the mockup still uses SF-C placeholders with a letter-like rune and banner runes (phases 4 and 5) |
| Matches the approved style frame | pass (same direction C) |
| Paint-over logged | pass (prompts.md); human paint-over still recommended |

Open: Spine project not built (no editor here); previews are rendered from the layers and the rig
plan describes the Spine setup. Meshy commercial terms not verified.

## Citadel casting: section 2b scorecard

Art-direction scores, not audience measurements. 5 = reads at the target size without explanation; 4 = reads with one minor loss; 3 = needs a second look. The six dimensions are phone thumbnail, instant read, light, alive at rest, win impact, and cohesion. A dash is not scored: a still cannot establish flicker, timing or impact. The half-second target is a visual review, not a timed player test.

| Asset | Phone | Read | Light | Rest | Win | Cohesion | Evidence / reservation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 stoic, take 1 | 5 | 5 | 4 | n/a | n/a | 5 | The frontal eyes and flat mouth survive at 128 px. Upright scepter is readable; crown points merge a little with gold trim. Stillness is the performance. |
| H1 wise, take 2 | 4 | 4 | 5 | n/a | n/a | 5 | Heavy lids and stacked hands sell patience; a darker face is deliberate, but the short visible scepter can read as a cane. |
| H1 imperious, take 4 | 5 | 5 | 5 | n/a | n/a | 4 | Raised chin plus diagonal scepter is the strongest command silhouette. The jeweled head of the scepter competes with the face at 128. |
| Lily Crown crest | 4 | 5 | 4 | n/a | n/a | 5 | The eyes and crown read as a single heraldic device. At seal size the split lily pad is secondary; the device does not depend on it. |
| Base A: Gilded Court | 5 | 5 | 4 | n/a | n/a | 5 | Warm gold over a dark grid, with a clear center axis from king to Cast. Side instrument labels are small. |
| Base B: Emerald Chapel | 4 | 5 | 5 | n/a | n/a | 5 | Stained glass separates the warm objects; the brighter glass competes with the wheel at thumbnail size. |
| Buy bonus manuscript | 4 | 5 | 4 | n/a | n/a | 5 | Different decree illustrations, prices and seals distinguish the offers. On a scaled landscape thumbnail the small stage and Royal Hoard captions need a closer look. |
| Settings manuscript | 4 | 5 | 4 | n/a | n/a | 5 | Facing pages separate illumination from controls. Slider diamonds read first; the explanatory text is secondary at phone size. |

Menu verification: `node art/citadel/menus-render.mjs` captured both pages at 1920x1080 with both the hall backdrop and shared crest loaded. Browser tests passed for the two decree terms, keyboard preview and Escape/focus return, sliders, high contrast, reduced motion, local persistence, reset, and 390x844 mobile fit/target size. These are previews, not live wagers or an audio-engine integration.

Casting checks: twelve different source hashes (four per performance); three registered 1024x1024 masters; three 128x128 exports verified pixel-for-pixel against a Lanczos reduction; transparent corners. User subsequently selected 02 / Wise; see `art/_anchor/approved_direction.md`. No H2 art in this checkpoint.

Expanded board browser proof: 42 cells, each 128x128, in a 768x896 grid; centered throne above the grid, HUD below it, and nine lit candles in one iron stand. Both base layouts have 30 cells and zero lit candles. Both menu links were exercised from the board.

## Rename pass: Croakmancer wordmarks

Visual review of `art/branding/wordmark/CROAKMANCER_wordmark_options.jpg` (dark, light, 300 px tile, 150 px tile, 120 px wide mark). Not a timed player test.

| Option | Dark | Light | Tile 300 | 150 tile / 120 px mark | Weakest detail |
| --- | --- | --- | --- | --- | --- |
| A Royal Capitals | 5 | 4 | 4 | 3 | Thin decorative serifs and the arch blur at 120 px; the crest crowds the portrait frame in the tile. |
| B Gothic Charter | 5 | 5 | 5 | 4 | Blackletter is the least familiar letterform; the drop shadow is heavy on parchment. |
| C Carved Banner | 5 | 5 | 5 | 4 | Uncial K and M are stylized; the small crest above the ribbon is minor at tile size. |

Rename checks: grep over every active text file finds no old names outside the deliberate exceptions listed in `art/branding/NAMES.md`. Board and menu captures rerendered and their browser tests pass with the new copy (`node art/citadel/board-render.mjs`, `node art/citadel/menus-render.mjs`).

## Motion overhaul: core rules scorecard

Scored from rendered frames and the source timings (`art/spine/citadel-motion/TIMING_SHEET.md`), 1 to 5 per rule; n/a where the rule does not apply by design. Rules: 1 anticipation, 2 squash and stretch, 3 overshoot and settle, 4 smear, 5 hit-stop, 6 timing contrast, 7 follow-through, 8 layered payoff, 9 escalation, 10 easing. Not a player test; 60 fps is deterministic frame output in headless Edge, not a measured phone.

| Animation | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Weakest point |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Reel spin + land | 4 | 5 | 4 | 5 | n/a | 4 | 3 | 3 | n/a | 5 | No shake or light on the last reel; dust is small at phone size |
| Symbol land | 3 | 5 | 4 | n/a | n/a | 4 | 3 | 2 | n/a | 5 | Short drop (8 px), small dust |
| Hexbook tease + land | 5 | 4 | 4 | 3 | 4 | 5 | 3 | 5 | n/a | 5 | Teeth snap is only 2.8 px |
| Hex Wheel | 5 | 3 | 5 | 4 | 4 | 5 | 3 | 4 | n/a | 5 | Dial is small on the side panel (90 px) |
| Fireball | 5 | 4 | 3 | 5 | 5 | 5 | 3 | 5 | n/a | 4 | Flight path is a straight drop; refill reuses one result grid |
| Toad Storm | 4 | 5 | 4 | 3 | 3 | 4 | 3 | 3 | n/a | 5 | Crest frog stand-in until the Hex Toad is painted |
| Transmute | 3 | 3 | 2 | 3 | n/a | 3 | 2 | 3 | n/a | 4 | Weakest scene: wave is faint and flips have no pop overshoot |
| Dud | 5 | 3 | n/a | 3 | n/a | 5 | 3 | n/a | n/a | 5 | Works as intended; the puff could be smaller still |
| King Croakus max win | 4 | n/a | 4 | n/a | 4 | 5 | 4 | 5 | 5 | 5 | Gold blast is radial rays; no coins |
| Winning line | 4 | 5 | 4 | 2 | 3 | 4 | 2 | 3 | n/a | 5 | No burst into sparkles at the end |
| Candle ignition | 4 | 4 | 4 | n/a | 3 | 4 | 3 | 2 | n/a | 5 | Small on the candelabrum at phone size |
| Backfire stage up | 4 | 3 | 4 | 3 | 3 | 4 | 3 | 5 | 5 | 4 | Board cracks are implied by recoil, not drawn |
| Hex Hour trigger | 5 | 4 | 4 | 4 | 5 | 5 | 3 | 5 | n/a | 5 | Swamp is a placeholder until BG2 is painted |
| Big win tiers | 4 | 4 | 4 | n/a | 3 | 4 | 3 | 5 | 5 | 4 | Coins fall straight; no toads tumbling |
| Spine H2 to H5 clips | 5 | 4 | 4 | 4 | 4 | 4 | 4 | n/a | n/a | 4 | Unbound: timing only until the art exists |

Follow-through (rule 7) is the lowest column: capes, beards and steam belong to H2 to H5, which have keyed follow-through in the rig but no art yet.

Checks: `test-core.cjs` 111 assertions; `reels.test.cjs` every frame of 9 scenes in normal and reduced modes; `test-browser.mjs` all 15 scenes, tap-to-skip, win > bet gate, particle ceiling 64, optical screen (one broad brightening in Turbo Fireball, none elsewhere); spine-core 4.2 parse of all 5 rig files.

## Phases 3 and 4: premiums H2 to H5, lows, Hexbook and Hex Toad (section 2b)

Checked by the parent on the exported files: every PSD reopened with psd-tools recomposites to its framed master with alpha difference 0 and RGB difference at most 1/255; clips probed with ffprobe (premium idle 90 frames / 3.0 s, premium win 60 frames / 2.0 s, symbol win 40 frames, land 12 frames, all 512x512); every 128 px export is RGBA with transparent corners. Motion is judged from key-frame sheets, not a timed in-game test.

| Asset | Thumbnail test | Instant read at 128 | Light sells it | Weakest visible detail |
| --- | --- | --- | --- | --- |
| H2 Ignatia (gold frame) | Pass | Pass: crimson robe, fire in the bucket | Pass: bucket fire lights her face from below | The win hoist lifts the bucket only a little; the flames and steam carry the gag |
| H3 Grimsby (silver frame) | Pass | Pass: green eyes on him and on the chair | Pass: eye glow tints the beard | The chair bow is a deformation of the flat painting; a real stand-up needs a repainted separate chair |
| H4 Mossbeard (bronze frame) | Pass | Pass: the beard village is the brightest warm spot | Pass | Spores are small at reel size |
| H5 Gerald (stone frame) | Pass | Pass: raincloud silhouette | Pass, soft | Lowest contrast of the five, as intended for the lowest premium |
| L1 to L5 | Pass | Pass: red round, blue cone, green square, cream scroll, cyan slab | Pass: inner glow on every object | L4 scroll is the least saturated low |
| S Hexbook | Pass | Pass: teeth and violet flame | Pass | Does not yet outshine the premiums on the board as the brief asks; a stronger rim or a backplate is the next fix |
| T Hex Toad | Pass | Pass, sign blank for the engine text | Pass | Win lift is a modest hop |

Code paint-over and code animation are not a human paint-over or a Spine rig; hidden areas behind cut parts (Ignatia's bucket, Grimsby's chair) still need an artist.

## Phase 5: backgrounds, ambient and G3

Full detail in `art/backgrounds/BACKGROUNDS_QA.md`. Checked by the orchestrator, not only the build agent:

- 46 background PNGs at 1920x1080 and 1080x1920 plus 4 G3 PNGs: sizes match (script check), no strong magenta with visible alpha in any BG layer.
- `art/ambient/`: 8 PNG atlases (AMB1 to AMB6 plus 2 glow maps) and `ambient.json` with frame size, 24 frames, 12 fps, loop, blend mode and seed per loop.
- `parallax_preview.mp4`: 1280x720, 30 fps, 300 frames, AAC audio. The first cut used a 0.4 s crossfade between the hall and the swamp; the user rejected it. It is now the Hex Hour transition from brief 12.6 (`art/backgrounds/hexhour.py`): the Hexbooks rattle, fly to center, collide with a controlled bloom, and a green fire portal reveals the swamp. The impact sound peaks at 4.20 s, the same frame as the collision. Audio integrates at -15.4 LUFS. Largest frame-mean luma step is 11.9/255, at most 1 opposing swing per second.
- Reel rect mean luma below the surrounding ring in all three landscape composites: base 45.0 vs 54.2, bonus 45.0 vs 68.2, stage 3 45.0 vs 56.8.
- Visual review of the composites, G3 and four video frames: layered read works, no tearing or flashes seen.

| Asset | Result | Note |
| --- | --- | --- |
| BG1 hall | Pass | Cauldron balustrades sit tight against the board's lower corners; BG1d is not the brief's judges table |
| BG2 swamp | Pass | The moon sits mostly behind the portal arch in the composite |
| BG2-red | Pass | Lightning is static; animate it in the VFX phase |
| G3 | Pass | No text; glow map for the door light and lamps |
| AMB1 to AMB6 | Pass | Procedural and seeded; toad rain reads small at thumbnail size |

Not delivered: 2x masters and layered PSD sources for backgrounds (no AI upscaler; plain upscaling would fake detail). Hidden areas behind shelves and trees are code fills, safe only for the documented parallax offsets (up to 16 px at 1x on layer e).

## Phase 6 (part 1): F1, U1, U2, P1, M1 and the W1 Hex Wheel

Full detail in `art/ui/UI_QA.md`; insets in `art/ui/slices.json`. Built by `art/ui/build_ui.py`, tests in `art/ui/test_ui.py`. Checked by the orchestrator: `spin.mp4` is 448x448, 60 fps, 192 frames (ffprobe count), plus a review of `QA_9slice.png`, `QA_buttons.png`, `QA_hud_mock.png` and four spin frames.

| Asset | Result | Note |
| --- | --- | --- |
| F1 reel frame | Pass | Clean at 6x5, 6x6 and 6x7 with production symbols; corners intact |
| U1 panel | Pass | Plain slate center, thin border |
| U2 button | Pass with note | Three states read clearly; the wide 9-slice center smears the marble veining |
| P1 Royal Hoard | Pass | Calm water center holds the engine number |
| M1 candles | Pass | The 20x32 spec pip is too small to read; a 40x64 large variant is also delivered. The frame is derived from U1 material |
| W1 Hex Wheel | Pass with note | Rig and spin (spin up, ticks, overshoot, settle, flare) work; three of four icons are code placeholders |

Not yet made: B1 and B2 buy cards, G1 emblem, G2 big win banner (Meshy spend limit). Text in the proof sheets is proof-only, never baked into assets.

## Logo

| Asset | Result | Weakest detail |
| --- | --- | --- |
| CROAKMANCER C Carved Banner, stacked (chosen) | Pass | The crest detail softens at the 150 px lobby tile; the name stays legible |

## 2x masters, layered PSDs and the 4-Hexbook Hex Hour transition

Path taken for the 2x masters: AI upscale (Real-ESRGAN `realesrgan-x4plus`, x4, GT 1030, tile 128) the 12 raw v6 takes that feed `build_backgrounds.py` (the coherent hall L/P, the swamp plate L/P, the moon sky L/P, the red storm L/P, the lily take, the reed take, G3 L/P), cached in `art/_raw/v6/_upscaled/` (gitignored, regenerable from the committed raw takes), and re-run the exact same per-layer split (`decompose_hall`, `decompose`, `moon_sky`, `cutout`) at that resolution with `art/backgrounds/build_2x.py`, fitting down to 3840x2160 / 2160x3840 instead of 1920x1080 / 1080x1920. All mask/tone/local-light math in the original pipeline already uses 0..1 normalized coordinates, so only the pixel-absolute constants needed rescaling: Gaussian blur radii in `mask()`/`pull_fill()` by the raw upscale factor (x4), and the unsharp/glow blur radii in `glow()`/`sharpen()` by the master's own output factor (x2); `moon_sky()`'s raw-space anchor pixels are rescaled x4 and its output-space disc center/radius x2. `build_backgrounds.py` itself was touched only for two things unrelated to the 1x look: an optional grid override on `board()` (for the 4-book video board) and a `_2x`/`board_grid_hexhour.png` exclusion filter in `verify()`'s file-set check. A full rerun of `build_backgrounds.py` still passes `verify()` unchanged (60 1x PNGs decoded, reel/ring luminance asserted, video probed: H.264 1280x720 30fps 300 frames, max average luma step 11.57/255, flash guard 1 swing/s).

Delivered: 46 `*_2x.png` (BG1a-e, BG2a-e, BG2-red and their `_glow` maps, both orientations, plus `G3_loading*_2x.png` in `art/branding/`), all RGBA, exact 3840x2160/2160x3840, alpha non-empty, decoded and checked. 8 layered PSDs (psd-tools 1.27, ZIP compression): `art/backgrounds/psd/BG1_base_{L,P}.psd`, `BG2_bonus_{L,P}.psd`, `BG2_bonus_stage3_{L,P}.psd`, and `art/branding/psd/G3_loading{,_portrait}.psd`, one normal-mode layer per depth plane plus a linear-dodge(add) `_glow` layer on top of each; reopened and composited to confirm layer names, blend modes and canvas size. Size added to the repo: 115 MB PNG. The PSDs (422 MB) and the 195 MB upscaled-raw cache are gitignored to stay inside the Git LFS quota; `python art/backgrounds/build_2x.py` regenerates both.

Quality checks: halo check on BG1e (candle stands), BG1c (banner) and BG2d/BG2e (lily pads/reeds) composited over a black and a near-white matte at their native alpha edges, no color fringe, edges are the same designed soft feather as the 1x pipeline. Tiling-seam check: edge energy at the upscaler's 512 px tile boundaries (128 px input x4) compared against random off-boundary positions on the upscaled hall plate, no systematic spike. 100% crop comparison sheet (`art/backgrounds/_qa_2x/_qa_compare_*.png`): plain 1x-to-2x Lanczos vs the Real-ESRGAN 2x master on the same pixel crop; the BG1a stained glass and BG1c bookshelf crops show visibly sharper linework and tracery on the AI side, not just a blurrier resample.

Hex Hour now moves 4 Hexbooks, matching the game design (Hex Hour triggers on the 4th Hexbook, not the 2nd). `board_grid_hexhour.png` (new, preview-only) clones the existing rendered Hexbook cell (identical substrate and glow treatment, pixel-for-pixel) into two more cells, (0,1) and (1,3), alongside the original (5,2) and (3,4), putting all 4 books on different reels (0, 1, 3, 5) and mirroring 3 of the 4 `timeline.js` book cells `[[0,1],[1,3],[3,0],[5,2]]` (the 4th, (3,4), is kept because it is already baked into the existing 2-book mockup and the brief asked to add cells, not move the existing ones). `BOOK_CELLS` in `hexhour.py` is now `((5,2),(3,4),(0,1),(1,3))`; the per-book flight path and sprite rotation, previously hardcoded for exactly 2 books (`i==0` branches), are now derived per book from which side of the collision point its origin cell sits on, so it generalizes to N books and all 4 fly in from 4 different board positions and collide at the same `CENTER` point. Used for the whole base section of `parallax_preview.mp4` (not only from the windup onward) so the board never visibly "pops" an extra pair of books mid-clip; the still `compose_*.png` frames are untouched and keep the original 2-Hexbook `board_mockup_grid.png`. Verified visually: a single frame around the mid-flight point (t=3.95s) shows exactly 4 distinct glowing books converging from 4 directions with independent trails, and an `ffmpeg select+tile` contact sheet across the whole clip confirms a smooth windup, flight, soft (non-full-white) bloom, green portal reveal and settle, with no glitches. Audio sync: the impact cue peak was measured directly from the rendered `parallax_preview.mp4` audio track at t=4.2376s, 37.6 ms after the t=4.20s collision frame (`START+IMPACT`), i.e. inside the attack of the same `sfx_books_collide_impact` cue used before (unchanged mix/cue levels); photosafe flash guard still passes (max average luma step 11.57/255, 1 opposing swing/s, both under the 12/255 and 3/s limits).

## Phase 8 final QA

**Disposition: strict delivery audit passed.** All 47 requested production IDs/groups were audited with zero strict failures. The visual and workflow notes below remain open where indicated. `qa/audit.py --strict` writes `qa/audit.json` and `qa/audit_table.md` and returned exit code 0. The legacy SF-A/SF-B/SF-C checkpoint proofs are indexed separately and are not shipping assets. The current style reference is `citadel/H1_wise.png`.

The four contact sheets in `qa/` cover native 128 px symbols, UI, backgrounds with ambient samples, and VFX with particle samples. The visual pass is a static thumbnail proxy, not a timed half-second phone/player test or a frame-by-frame motion review. Rig notes use the source inspection and existing per-area QA, not a new playtest. No unintended lettering, third-party marks or watermarks were visible in the sampled assets. Review-sheet labels, engine overlay text and the separate approved wordmark are not baked into the production plates.

Pass with note can mean criteria not applicable (for example adult character on a flask), a documented production convention, or a specific limitation. Alpha verdicts cover present exports only. The two-matte probe compares semitransparent pixels to nearby high-alpha color; a suspect score can also come from highlights, textures, fades or a deliberately soft edge. It is not proof of a halo or of fringe-free art.

All eight local background/loading PSDs opened with the expected 2x canvas and named normal/emission layers. They are regenerable source, not versioned. All five DragonBones skeleton/atlas triplets passed structural checks; the area README records the earlier Edge runtime test, which was not rerun here. The six VFX previews decoded with ffprobe at 30 fps and 36/24/18/60/15/9 frames respectively. The ambient metadata describes 24-frame loops at 12 fps; only representative static poses were visually sampled here.

| ID | Sizes and source | 128 px / quick read | Lighting and rim | AI artifacts | Alpha | Symbol color | Adult character | Rig or parallax | Glow | No text / brand | Approved style | Paint-over log | Weakest visible detail |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass | Pass | Pass | Heavy shadow compresses the stacked hands and scepter into the small gold sill; emerald overlaps L3/T, but crown and bust separate them. |
| H2 | Pass | Pass | Pass | Pass | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass | Pass | Pass | Bucket flames compete with the face and obscure the top rim; cool hair edge and adult profile still read. |
| H3 | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass | Pass | Pass | The chair and gripping fingers merge in shadow; silver frame separates the muted green portrait from H1/L3. |
| H4 | Pass | Pass | Pass | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass | Pass | Pass | Tiny mushrooms merge into beard texture at 128 px; the warm face and bronze frame survive. |
| H5 | Pass | Pass | Pass | Pass | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass | Pass | Pass | Fine rain disappears at thumbnail size; the dark cloud and cyan wash do the reading. |
| L1 | Pass | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | The dark red interior goes nearly flat in the neck; the bright glass outline preserves the flask shape. |
| L2 | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | The iris looks like a whirlpool at 128 px; cyan overlaps L5, but teardrop versus square separates them. |
| L3 | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | The glass skull can be mistaken for reflections; emerald overlap with H1/T is buffered by the boxy silhouette. |
| L4 | Pass | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Gold ribbons fall into the pale paper's bright edge; the scarlet seal holds the focal point. |
| L5 | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Edge chips are fine and the cyan overlaps L2; the footprint and large spiral resolve it. |
| S | Pass | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | The backlit purple corona slightly buries the teeth, but it reads as the brightest and most important symbol. |
| T | Pass | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Small round frog can read as cute and fingers are tiny; its age is not provable from a stylized toad. The board is visibly blank. |
| BG1a | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Window silhouette and dark reel center work; portrait center masonry is very low contrast. |
| BG1b | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Thin isolated posts almost disappear when seen without the other depth planes. |
| BG1c | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Shelf and banner join reads dense at thumbnail size; clean enough in the composite. |
| BG1d | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The low contrast cauldron/table collapses into a narrow cloth stripe at a glance. |
| BG1e | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Repeated slim candle posts are easy to miss in isolation; golden glow reads in context. |
| BG2a | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The moon is small in landscape despite the brief's huge-moon direction; portrait reads larger. |
| BG2b | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Distant tower tip is faint and almost reads as a stack of floating lights. |
| BG2c | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Thin branch tips disappear into the tree silhouette at reduced size. |
| BG2d | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Bright points on the pads can dominate a very shallow slice of pond; soft cutout merits matte inspection. |
| BG2e | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Reed cuts are intentionally dark but nearly invisible in isolation; soft edge merits matte inspection. |
| BG2-red | Pass with note | Pass | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Lightning is punchy; tangled near-white forks can compete with the frame outside the dark center. |
| AMB1 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Individual brown motes are almost lost on a dark matte. Subtle by design. |
| AMB2 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Green glints read as firefly pairs but do not have spatial falloff until composited. |
| AMB3 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | At small sizes the flame reads as an oval ember rather than a pointed tongue. |
| AMB4 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Two very faint broad diagonal shafts; no lit surface is part of this layer. |
| AMB5 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Fog almost disappears on dark; no tiled seam is visible from this one pose, which does not prove motion continuity. |
| AMB6 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Falling toads are tiny and read as strokes at contact-sheet scale; not human portraits. |
| F1 | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The 32 px corners read; tightly packed gold ornament and rail junctions warrant a native-scale look. |
| W1 | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Pass | Four colored icons read apart; smoke looks like a glowing flower, and the pointer/rim sits close to the border. |
| P1 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Basin ripples are barely visible in the dark center; keeps the number area calm. |
| M1 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The unlit pip and plain frame are subdued, but the green charged state separates clearly. |
| U1 | Pass with note | Pass with note | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | The corner inlay is tiny, and its role overlaps M1/P1 when isolated. |
| U2 | Pass with note | Pass | Pass with note | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Pressed is darker; the 2 px displacement is subtle and would be easier to confirm in a live interaction. |
| B1 | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Falling toads can read as green gems when small; the empty top third and saturated reel strip remain distinct. |
| B2 | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Very angular green lightning resembles a graphic zigzag and the sky-to-storm blend is soft. |
| G1 | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Crossed wand tips and crown are dense near the face; the gold banner itself is blank. The approved logo is separate. |
| G2 | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Pass | Curl-to-rail joins are busy; rainbow is visibly multicolor but the small red area is weak next to blue/violet. |
| G3 | Pass with note | Pass | Pass | Pass | Pass | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The spill and doors read immediately, but the crest above them is hard to identify in portrait. |
| X1 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Core approaches white and fine trails merge at small sizes; silhouette still reads as fireball. |
| X2 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Leading edge reads well; violet material left of it becomes a low-contrast haze. |
| X3 | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass with note | Pass | Continuous ring is visible, but rounded repeating tufts still suggest beads/a wreath at board scale rather than loose smoke. |
| X4 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Thin blue side forks and green impact ring fade quickly; the later samples are intentionally faint. |
| X5 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Water crown is strong in the peak pose; later droplets become small green chips. |
| X6 | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | The brightest four-point glints dominate and other warm sparks vanish early at reel scale. |
| particles | Pass with note | Pass | Pass with note | Pass | Pass with note | Pass with note | Pass with note | Pass with note | Pass | Pass | Pass | Pass | Spark versus ember shape is clear in isolation but the two warm sprites may merge with dense emissions. |

### Missing or flagged

- **Fixed: seven layered symbol PSDs.** L1-L5, S and T now have 1024×1024 PSDs next to their PNGs, with the object cutout, separate light passes where used, and S’s radiant backplate below the book. The Linear Dodge (Add) glow is hidden by default, matching the static PNG. All seven recompose within 1/255 in RGB and exactly in alpha.
- **Fixed: thirteen native 2x groups.** AMB1-AMB6, X1-X6 and all four VFX particle textures have independently rendered 2x PNGs, including separate glow where applicable. AMB4 is itself additive. `scale2x` metadata specifies matching playback and updated atlas geometry; no atlas exceeds 4096 px. The 1x image files retained their SHA-256 hashes. `qa/native_2x_crops.png` compares matched AMB6 and X5 poses at both densities.
- **UI source conventions:** F1, P1, M1, U1, U2 and the main W1 wheel have procedural or component sources, not single hand-authored layered PSDs. W1 does ship three painted icon PSDs, separate moving plates and spin data. B1, B2, G1 and all four G2 tiers ship PSDs. G1 is the text-free emblem, not the approved stacked wordmark.
- **Paint-over:** the delivery documents code masks, keying, blend, color, light and edge work rather than human paint-over. Premium hidden material combines v8 Meshy plates with registered code compositing. Artist cleanup remains optional for the weakest details in the table; nothing artistic was changed in this audit.
- **Background reveals:** hidden areas are code fills, safe only for the documented preview amplitude: BG1 up to ±5 px horizontal / ±3 px vertical; BG2 up to ±11 px horizontal / ±6 px vertical at 1280x720. The regenerable PSDs are gitignored by design and depend on the local Real-ESRGAN build/cache; clean-checkout regeneration was not rerun.
- **DragonBones approximations:** H1 replaces the true gold burst with one fading glow; H3 uses a fixed chair pivot; H4 scales the beard rather than performing the radial deformation. H2 steam/flames and H5 rain/lightning, some other particles, and pixel-warp breathing do not carry over. Glow slots use normal blending until the engine applies runtime-compatible additive blending. Do not treat preview parity as proof of full VFX parity.
- **Matte and readability follow-ups:** heuristic review on H1, H2, H3, H4, H5, L2, BG2d, BG2e, F1, W1, P1, M1, U1, B1, B2, G1, G2, X3. No clear background-colored halo was visible on the dark contact sheets, but small bright-matte edge artifacts are not ruled out. L2/L5 and H1/L3/T share hue families; shape and framing carry the distinction. X3 is a continuous ring now, but recurring tufts still look bead-like at reel scale. Recheck these on a real phone with live motion before declaring all section 9 visual items closed.
- **Rights and distribution:** the project decision excludes real-money use. `docs/LEGAL_REVIEW.md` records that ElevenLabs paid non-beta generation is the commercial-license path, and flags browser delivery of isolated SFX or sound sprites as a separate redistribution issue even with a paid plan. Meshy outputs are not guaranteed unique or exclusive. This audit does not clear commercial audio distribution or grant exclusivity; keep the job/plan records and revisit rights if scope changes.
- **Mechanical fixes:** the symbol, ambient and VFX generators now rebuild the deliverables above. Previously committed files that changed were archived in `art/_v2_rejected/` before replacement. No committed art was deleted or moved.
