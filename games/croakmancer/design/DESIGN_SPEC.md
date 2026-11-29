# Croakmancer design spec (four layers)

Standard: `hyphaemind/slot-studio` `docs/SLOT_DESIGN_SPEC.md`. Status column values: **Built** (in the live
demo or tests), **Partial**, **To build**. Math numbers marked "0.4.0" come from the math 0.4.0 production run
(`artifacts/croakmancer/math/production/math-report.md`) and its independent audit (`math/audit/AUDIT.md`,
section math 0.4.0).

## Layer 1. Math

| Item | Value |
| --- | --- |
| Grid | 6x5; Hex Hour grows to 6x6 at stage 2 and 6x7 at stage 3 |
| Pay model | scatter pays, 8+ of a symbol anywhere, tumbles; bands 8-9, 10-11, 12+ |
| RTP | 96.2000% every mode (0.4.0) |
| Volatility | high; base std 12.82 per cost (0.4.0) |
| Max win | 10,000x base bet; base max-win odds 1 in 5,000,000 (0.4.0) |
| Hit frequency | 1 in 3.46 base spins (0.4.0) |
| Win above bet | 14.36% of base spins (0.4.0) |
| Hex Hour | 1 in 300 base spins, 1 in 183.99 in Royal Petition (0.4.0); 4/5/6+ Hexbooks give 10/12/15 spins; 3+ in Hex Hour +5 |
| Hex Wheel | Fireball, Transmute, Toad Storm, Dud at 50 each of 200 (25% each) plus Double Hex 6/8/12/16 by stage (0.4.0) |

Bet modes and buys. Every buy is priced from its natural mean (price = natural mean / freegame RTP share,
rounded to 5x) and served with `strategy: natural`, so every mode returns 96.2000%.

| SKU | Cost | Guarantees | Served mean | Max-win odds | Status |
| --- | --- | --- | --- | --- | --- |
| Base | 1x | normal play, Royal Sneeze 5% of spins | 3.33x per spin | 1 in 5,000,000 | Built (0.4.0) |
| Royal Petition (ante) | 1.25x | base game with Hex Hour 1 in 183.99 instead of 1 in 300, same rules | 4.13x per spin | 1 in 5,000,000 | Math built (0.4.0); frontend pending |
| Bribe the King | 120x | Hex Hour, 10 spins, stage 0, Hoard 0 | 115.44x | 1 in 41,667 | Built (0.4.0) |
| Royal Backfire | 405x (315x in 0.3.1) | 10 spins at stage 1, Hoard 5, premium-heavy strips FB5-FB7 | 389.61x | 1 in 35,273 | Math built (0.4.0) |
| Royal Decree | 645x | 10 spins at stage 2 (6x6, 6 candles), Hoard 15, heavier plates from stage 3 | 620.49x | 1 in 38,760 | Math built (0.4.0); frontend pending |
| Toadpocalypse Now | 835x | 7 spins at stage 3 (6x7, 9 candles), opening Toad Storm, Crown Toad, Double Hex weight 50 at stage 3 | 798.46x | 1 in 40,161 | Math built (0.4.0); frontend pending |

0.4.0 served shapes (quantiles 10/25/50/75/90/99% and the full acceptance table are in `math/audit/AUDIT.md`,
math 0.4.0; every mode passes `natural_shape_check.py`).

Known limit: with a 10,000x cap, an 835x buy can return at most about 12x its price, which caps how volatile
the top buy can be. Raising the cap is an owner decision (probe scenarios in `design/excitement_pass/cap_scenarios.py`).

## Layer 2. Mechanics

Special symbols:

| Symbol | Lands | Does | Persists |
| --- | --- | --- | --- |
| Hexbook (S) | any cell, base and Hex Hour; can arrive with tumbles | 4/5/6+ trigger Hex Hour; 3+ in Hex Hour +5 spins | no |
| Hex Toad (T) | placed by Toad Storm only, never on strips | carries a plate (2x to 100x); on a winning spin the plates (plus Hoard from stage 1) multiply the spin win; on a dead spin it hops into the Royal Hoard | for the spin |
| Crown Toad | Toadpocalypse Now only: the biggest toad of the opening Toad Storm | its plate adds to every winning spin's toad sum; survives tumbles and Fireball | rest of the bonus |

Systems and how they read each other:
1. **Royal Hoard (accumulating):** grows by the plates of toads on dead spins; from stage 1 it adds to every
   winning spin's multiplier; doubles once at stage 2; pays out hoard x bet at Hex Hour end (0.4.0).
2. **Backfire Candles (accumulating):** +1 per dead Hex Hour spin; 3/6/9 candles = stages 1/2/3, each +3
   spins; stage 2 grows the board to 6x6 and doubles the Hoard; stage 3 grows it to 6x7 and forces 2+ toads
   per Toad Storm. The meter reads dead spins, which also feed the Hoard: one bad spin feeds both systems.
3. **Hex Wheel (discrete):** every Hex Hour spin casts Fireball, Transmute, Toad Storm or Dud; 0.4.0 adds a
   Double Hex segment (two spells, fixed order Fireball, Transmute, then Toad Storm) whose weight rises by
   stage; the spin after a stage-up always casts Toad Storm.
4. **Royal Sneeze (discrete, base):** 5% of base spins, Fireball or Transmute before resolution.

Tier identity (each differs in start state, look and at least one rule):

| Tier | Start | Rule difference | Visual identity |
| --- | --- | --- | --- |
| Stage 0 Hex Hour | 6x5 | Hoard does not add to wins | night swamp, green moon |
| Stage 1 Backfire | 6x5 | Hoard adds to wins | lightning strike, green glow |
| Stage 2 Toadquake | 6x6 | Hoard x2, new row | heavy shake, row erupts, amber grade |
| Stage 3 Toadpocalypse | 6x7 | 2+ toads every Toad Storm | red sky, storm |

Resolved in 0.4.0: an interim wheel had Dud on 83 of 200 segments (41.5%) to fund the new features. The
produced wheel has Dud and Toad Storm on 50 of 200 each (25%); the extra Toad Storms are paid for by fewer
toads per storm (1/2/3 at 80/17/3) and smaller plates (2/3/5/10/25/50/100 at 1120/520/220/50/10/3/1).

## Layer 3. Choreography state machine

| State | Entry trigger | Duration | Camera | VFX | On screen | Exit | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| entry | first visit, after startup | until continue | centered wordmark over the library | three framed panels: Hex Hour, Royal Hoard, and theoretical base cap | one continue button | idle | Built, desktop and portrait |
| idle | round end | until input | static, 7 px parallax drift | ambient dust, fireflies | bottom dock: bonus, credits and last payout, cast amount and arrows, Cast, Autoplay, Turbo | spin press | Built, desktop and portrait |
| spin-start | CAST press | 120 ms | none | button squash, crest flash | balance debits | reels moving | Built |
| spin-loop | reels moving | 600 ms base, 250 ms turbo | none | reel blur | none | first stop | Built |
| reel-stop | per reel, 80 ms stagger | 90 ms each | 2 px drop bounce | dust puff on stop | symbols settle | last stop | Built |
| reel-stop anticipation | 3 Hexbooks landed and later reels can still land one | +900 ms per remaining reel | slow push to the board, 3% | rattling books, board dim 30% | remaining reels slow | stop | Partial: SDK holds plus book-gated tease |
| near-miss beat | anticipation ends with 3 Hexbooks, no trigger | 500 ms | push releases | books deflate | held frame | resolve | To build |
| win-reveal small | win above bet, under 2x | 600 ms | none | cell outline | amount pops in WIN | settle | Built (quiet ladder) |
| win-reveal nice | 2x to 10x | 1.2 s | none | sparkle on winning cells | snap-then-settle counter | settle | To build (tier missing) |
| win-reveal Big Hex | 10x | 2.5 s | 4% push | G2 gold banner, coin shower | eased roll-up | tap or end | Built (banner); shower To build |
| win-reveal Mega Hex | 25x | 3.6 s | 6% push | silver banner slam, rays | roll-up upgrades from Big | tap or end | Partial (threshold 50x today) |
| win-reveal Epic Hex | 50x | 5 s | 8% push, 2 px shake | jade banner, toad shower | upgrade slam | tap or end | Partial (threshold 250x today) |
| win-reveal Croakmancer | 100x and up | 6.3 s | 10% push | rainbow banner, G2 burst, Croakus reacts | upgrade slam | tap or end | Partial (threshold 1,000x today) |
| max-win reveal | 10,000x | 8 s | hold, then push | full burst, red-gold rays | MAX WIN plate | tap | To build |
| feature-trigger 4 Hexbooks | natural 4 | 4.2 s Hex Hour transition | books fly to center | white flash within limit | swamp reveal | Hex Hour intro card | Built (one version) |
| feature-trigger 5-6 Hexbooks | natural 5+ | +1.5 s | wider pull-back | extra book orbit, gold fire | "12 / 15 SPINS" card | intro card | To build |
| feature-trigger bought | buy confirm | 3 s | direct cut | SKU colour wash | start state shown (stage, Hoard, candles) | intro card | To build |
| feature-loop | Hex Hour spin | per spin | per stage | wheel cast, spell VFX, toad drops | SPIN WIN, BONUS TOTAL, SPINS LEFT, candles, Hoard | spins left 0 | Built |
| stage-up | 3/6/9 candles | 2.5 s | stage-specific (shake, row erupt, red sky) | banner with reward | +3 spins pop, board grows | next spin (Toad Storm) | Partial |
| feature-exit | spins left 0 | 4 s | pull-back | Hoard cash-out flight (0.4.0) | Hex Hour Complete card: total, spins, stage, Hoard | tap | Built (card); cash-out To build |
| idle-return | exit card closed | 1 s | settle | none | hall returns | idle | Built |

Counters: SPIN WIN eases in and out per tumble; BONUS TOTAL snaps then settles when a spin win flies in;
big-win roll-up uses an exponential ease with a hold at each tier crossing.

Buy confirm cards: each SKU gets its own colour and motion loop (Bribe green coin pouch, Backfire lightning,
Decree amber seal, Toadpocalypse red storm with crown). Status: To build (two cards today).

## Layer 4. Audio

Music beds (ElevenLabs Music, generated and loudness-checked, not yet wired): base loop 74.5 s; Hex Hour
layers l0 to l3 about 33.7 s each, same key and tempo; Hex Hour intro and outro stings.

| State | Music bed | One-shot on entry | Loop | Stacking | Status |
| --- | --- | --- | --- | --- | --- |
| idle | base loop continues | none | court ambience | none | Built (procedural bed today) |
| spin-start | continue | cast press | reel spin loop | over bed | Built |
| reel-stop | continue | stop thud per reel | none | over bed | Built |
| anticipation | duck -6 dB over 300 ms | Hexbook land (pitch up per book) | tease riser loop | riser over ducked bed | Built |
| near-miss | silence 250 ms, then bed back | book deflate | none | deliberate silence | To build |
| win small | continue | neutral result | none | over bed | Built |
| win nice | continue | win cue | counter ticks | over bed | To build |
| big win tiers | duck -10 dB | tier stinger | rising bed that escalates at each tier crossing, coin and croak ticks | stingers stack on the build bed | Partial (agent stopped by rate limit) |
| max win | cut to silence 1 beat | max-win hit | choir and brass swell | silence then swell | To build |
| feature trigger | cut base bed | Hex Hour arrival sting (4.2 s impact) | none | silence before the slam | Built |
| feature loop | Hex Hour layer by stage (l0 to l3 crossfade) | spell cast, wheel tick, stop | stage percussion | stingers over the layer | Partial |
| stage-up | layer up | stage stinger | none | over bed | Partial |
| feature exit | outro sting, then base loop fades in | total resolve | none | none | Partial |

## Quality gate answers

1. Sound off, one second: the stage is readable from board size, sky grade and candles (Built for stages 0
   to 3). Buy SKUs entering a bonus are not yet distinguishable: To build (bought trigger and SKU wash).
2. Buy confirm cards: only two have art and they share motion: fails today; four distinct cards To build.
3. Mechanics to learn: Royal Hoard, Backfire Candles and toad plates: passes.
4. Anticipation and near-miss audio: anticipation passes; near-miss silence beat To build.
5. Floor benchmark: two accumulating systems that feed each other (Hoard and Candles) plus a discrete wheel
   and a sticky Crown Toad; four tiers with rule differences; trigger cutscene scaled by strength is still To
   build, so the design clears the floor on mechanics and math but not yet on cutscene variety.

## Next build order

1. Math 0.4.0: rebalance the Dud-heavy wheel, then production, independent replay and audit.
2. Win tiers to geometric thresholds (2x, 10x, 25x, 50x, 100x, max win) with the layered big-win audio.
3. Trigger cutscenes by strength and per-SKU bought entries; four buy confirm cards.
4. Near-miss beat and silence cues; wire the ElevenLabs music layers.
