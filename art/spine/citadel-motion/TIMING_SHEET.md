# Croakmancer motion timing sheet

Motion-only pass: same art, new timing. Runtime scenes are sampled at **60 frames per second** (f0 is the first frame). Spine clips (`rig/`) are keyed at **30 fps**. Every value below is read from the source that renders it: `reels.js`, `payoffs.js`, `motion-core.js`, `rig/CUES.json`.

## Global rules (motion-core.js, motion-host.js)

| Rule | Implementation |
| --- | --- |
| Easing | `ease` = cubic out (fast-out-slow-in) for every move; `smooth` (smoothstep) only for slow builds; reels use accelerate, cruise, brake (`scroll`); overshoots are damped sines or cosines. No linear tweens. |
| Turbo | Halves every duration (`timeline`: factor 0.5); same frames, sampled twice as fast. |
| Reduced motion | Duration x0.4, no camera shake, no flashes, no impact lighting (`hit` is a no-op), particle budget 12 instead of 64, large travel replaced by small nudges. |
| Skip | Any sequence longer than 120 frames (2 s) is skippable with one tap on the scene. |
| Celebration gate | `win`, `premiumWin`, `tierUpgrade` do not play unless win > bet (tested: equal, lower, zero, negative, NaN). |
| Particles | One shared pool, 64 sprites per frame, preallocated direction table; scenes cannot exceed it. |
| Photosensitivity | At most one full-screen flash per sequence (fireball impact, Hex Hour collision). Browser optical check: Turbo fireball shows 1 broad brightening, every other scene 0. |

## Base game

| Animation | Frames | Phases (frame ranges) | Holds / hit-stop | Squash, stretch, smear | Shake |
| --- | --- | --- | --- | --- | --- |
| Reel spin + land (`reelSpin`) | 96 (1.6 s) | 0-10 kick up 8 px (sine) and drop; 10 to stop: accelerate, cruise, brake; reel stops at 60, 65, 70, 75, 80, 85 (left to right) | none | spin: symbols stretch up to 1.42x tall (width 1/stretch), two ghost trails, 3 light streaks per reel when speed > 4 px/frame; land: 30% squash per symbol, row-staggered by 2 frames, overshoot +7% and settle within 12 frames, dust puff | none (kick only) |
| Symbol land (`symbolLand`) | 15 (0.25 s) | 3 symbols drop 8 px over 6 frames, contacts at 2, 4, 6 | none | 30% squash in 3 frames, overshoot, settle by frame 12 (0.2 s) | none |
| Hexbook anticipation + land (`scatter`) | 138 (2.3 s) | 19 first book lands; 25-50 tension: board darkens to 42%, camera pushes in 5%, books rattle +/-2.2 px, glow auras, heartbeats at 29-37 and 37-47 (plus 60-70, 76-86); 50 trigger book slams; 54-80 violet shockwave ripples across the board; 96-137 release | trigger book holds 4 frames on contact | book falls 50 px with a 0.31 rad tilt; 30% squash; teeth snap (upper strip of the real book art lifts 2.8 px and closes, frames 4-12 after contact) | 6 px, 16 frames, quadratic decay, from 54 |
| Hexbook impact (`hexbookLand`) | 42 (0.7 s) | 0-15 drop, 15 contact, teeth snap 19-27 | 3 frames | 30% squash, overshoot | none (local light only) |
| Winning line (`win`) | 90 (1.5 s) | 0-5 wind-up (pull to 1.13 tall, 0.92 wide); 5-8 squash (0.70 tall, 1.20 wide); 8-28 release to 1.0; win line and glow; count-up 8-74; final punch-scale 74-86 | 5-8 | 30% squash, volume kept | none |
| Royal Sneeze | not built in this pass | uses Fireball or Transmute timings with a 2 px shake per the brief | | | |

## Hex Wheel and spells

| Animation | Frames | Phases | Holds | Squash, stretch, smear | Shake |
| --- | --- | --- | --- | --- | --- |
| Hex Wheel (`hexWheel`) | 144 (2.4 s) | 0-15 wind back 0.12 rad; 16-105 spin 2.25 turns (smoothstep: fast middle, slowing ticks; one tick mark per 5 degrees, sparks once it slows); 70-118 tension glow tightens; 106-119 overshoot 0.22 rad and click back (damped cosine); 119 rays and a ring burst off the dial; 120-136 the chosen spell (fireball) flies out, grows with a 25% overshoot; label pops in 121-129 | 119-123 pop (dial scales 16% and settles) | rotational smear: 3 ghost faces and bright arcs scaled by angular speed | none |
| Fireball (`fireball`) | 78 (1.3 s) | 0-20 charge: orb grows from r 10 to 44, embers spiral in; 14-21 pull back 10 px; 21-22 launch smear (2.4x stretch); 23-30 flight with a trail; 31-33 impact; 34 payoff: full-screen warm flash (7 frames), 3 shockwave rings, radial light burst, 40 + 14 embers, dust; 36-55 every low chars and crumbles (staggered by column); 56-77 refills drop in from above with 30% squash | **31-33 hit-stop** (orb squashed flat, identical frames) | launch smear 2.4x, impact squash 0.62 | 10 px, 22 frames, quadratic decay, from 34 |
| Toad Storm (`toadStorm`) | 96 (1.6 s) | 4 Hex Toads land at 32, 41, 50, 59; each plummets 24 frames (131 px or more) with a tilt; plate spins in 8 frames (2.5 turns), overshoots 3 px, slams | plate 3-frame hold before the slam | 20% pre-impact stretch; 36% splat squash and splat decal; plate squash 25% | none |
| Transmute (`transmute`) | 84 (1.4 s) | 12-61 purple wave sweeps the reels diagonally; 6 lows flip like cards as the wave passes (14 frames each) into the premium | none | flip width to 4.5%, 8% stretch at edge-on | none |
| Dud (`dud`) | 96 (1.6 s) | 0-28 big charge (orb to r 30, sparks in); 28-40 pull back 8 px; **40-66 long trembling hold**; 66-72 deflates (smear) to r 3; 72-95 a tiny grey puff and a smoke ring drift up, nothing else | 40-66 hold (comedy) | deflate smear 2.2x | none on purpose |

## Hex Hour and the Backfire Candles

| Animation | Frames | Phases | Holds | Squash, stretch, smear | Shake |
| --- | --- | --- | --- | --- | --- |
| Candle ignition (`candle`) | 48 (0.8 s) | 0-5 whoosh (flame shape closes in); 5-8 ignition; flame 1.40x settling to 1.0 by 24; +1 charge readout | 5-8 | flame 40% stretch | none |
| Backfire stage up (`stageUp`, stage 1, 2, 3) | 156 (2.6 s) | Starts at 24 (Backfire), 41 (Toadquake), 54 (Toadpocalypse); all lit candles flare; lightning; board recoils; stages 2 and 3: a new row erupts with debris over 31 frames; stage 3: sky and grade turn red, background toad rain; title and note 24-45 frames after start | none | row eruption overshoot | 4 px sine recoil, 18-frame decay |
| Hex Hour trigger (`hexHour`) | 180 (3.0 s) | 25-30 books wind up outward; 30-66 four books fly to the center on arcs (accelerating); 66 collide; 69-77 single white flash; 69-127 camera swoop into the Midnight Swamp (starts 35% too close and 60 px high, cubic out); 69-106 books blast out; 104-128 arrival title | **66-68 hit-stop** | books squash to 0.70 on collision, recover 69-82 | swoop instead of shake |

## Wins

| Animation | Frames | Phases | Holds | Notes | Shake |
| --- | --- | --- | --- | --- | --- |
| King Croakus max win (`premiumWin`) | 204 (3.4 s) | 0-23 perfectly still while the court dims; 24-55 slow blink down (real painted half and closed lids); **56-67 hold, eyes shut**; 68-89 eyes reopen; 90-94 wind-up (gold aperture contracts); 95 impact: 6 layers on the same frame (ray field to the screen edges, bloom, shockwave, contact glints, pooled debris, edge recoil); 98-203 gold fills the screen and decays while his face stays readable; banner "All Hail the Croakmancer" 105-130 | 56-67, 95-97 | He never moves; only the lids and the world around him do | 3 px edge-frame recoil 98-119 (the King is not shaken) |
| Big win tiers (`tierUpgrade`) | 240 (4.0 s) | Big Hex 0, Mega Hex 58, Epic Hex 116, CROAKMANCER 174, final value held 226-239; each tier adds rays (10, 14, 18, 22), more coins, Hex Toads and confetti (each tier adds a layer of 12 + 3 x tier pieces), trumpets from Mega Hex; count-up eases per tier (power 1.27) | final hold 226-239 | banner drops 13 px and punch-scales 14% on every tier; trumpets push out 14 px | banner jolt 7 px, 16-frame decay, on each upgrade |

## Spine clips (`rig/`, 30 fps)

All five files parse with the official `@esotericsoftware/spine-core` 4.2 runtime (`node rig/validate_runtime.mjs <files>`); bones move in all H2 to H5 clips; the H1 clips animate slots only (he never moves). Secondary motion (crown, beard, steam, cardigan) is hand-keyed follow-through on separate bones, not a native `PhysicsConstraint`, so the timing is deterministic and readable in this sheet.

| Clip | Frames | Anticipation | Smear | Hit-stop | Overshoot and follow-through |
| --- | --- | --- | --- | --- | --- |
| H1 `idle` | 90 | none (still) | none | none | crown glint 27-62, peak 44 |
| H1 `max_win` | 90 | none (still) | none | eyes closed 31-37 | blink 17-48 (half, closed, half), gold 50-87, hero 60. The full-screen explosion is the runtime layer (`premiumWin`) |
| H2 Ignatia `bucket_hoist_triple_flame_steam` (unbound) | 60 | 0-5 | 6-7 lift | 8-11 | flames 9, 10, 11 (to 3x); steam 12, 14, 16; handle rebound 22; dock 42; steam clear 52 |
| H3 Grimsby `chair_bow_collapse` (unbound) | 60 | 0-4 | 5-6 stand, 26-27 collapse | 28-32 floor | bow 10-19 with overshoot at 16; back rebound 35; beard rebound 40 |
| H4 Mossbeard `beard_inflate_window_cascade` (unbound) | 60 | 0-5 inhale | 6-7 | 8-11 | windows 10, 12, 14, 16; beard tip 18, nest 20; exhale 33; windows dark 55 |
| H5 Gerald `forced_smile_thunderstorm` (unbound) | 60 | 0-5 grimace | 6-7 | 8-11 | cloud sag 13; rain 15; lightning 20 and echo 26; thunder recoil 22; cardigan rebound 29; rain clear 53 |

"Unbound" means bones, slots and keys only: H2 to H5 are not painted yet, so no art is attached. Bind the regions when their art is approved.

## Run and review

From the repo root (Node 22+, Edge or Chromium, ffmpeg):
- `node art/spine/citadel-motion/test-core.cjs`: Turbo, reduced motion, celebration gate, skip threshold, particle ceiling.
- `node art/spine/citadel-motion/reels.test.cjs`: the nine reel and spell scenes, every frame, normal and reduced, deterministic.
- `node art/spine/citadel-motion/test-browser.mjs`: all 15 scenes in a real browser at phone landscape size (844x390), optical flash screen, tap-to-skip and the win > bet gate; writes `browser-qa.json`.
- `node art/spine/citadel-motion/render_comparisons.mjs`: the seven before/after videos in `comparisons/` with procedural audio (`motion_audio.mjs`).
- Open `review.html` over a local HTTP server to play any scene with Turbo, reduced motion and sound toggles.

Stand-ins, clearly temporary: the Hex Toad symbol (T) is not painted, so the crest frog plays the falling toads; the Midnight Swamp (BG2) is not painted, so Hex Hour arrives on a drawn placeholder. 60 fps was measured as deterministic frame output in headless Edge, not on a physical mid-range phone.
