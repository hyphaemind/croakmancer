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
| Royal Petition (ante) | 1.25x | base game with Hex Hour 1 in 183.99 instead of 1 in 300, same rules | 4.13x per spin | 1 in 5,000,000 | Built (0.4.0) |
| Bribe the King | 120x | Hex Hour, 10 spins, stage 0, Hoard 0 | 115.44x | 1 in 41,667 | Built (0.4.0) |
| Royal Backfire | 405x (315x in 0.3.1) | 10 spins at stage 1, Hoard 5, premium-heavy strips FB5-FB7 | 389.61x | 1 in 35,273 | Math built (0.4.0); omitted from 3-buy BonusMenu (covered by `bonus-menu.test.ts`) |
| Royal Decree | 645x | 10 spins at stage 2 (6x6, 6 candles), Hoard 15, heavier plates from stage 3 | 620.49x | 1 in 38,760 | Built (0.4.0) |
| Toadpocalypse Now | 835x | 7 spins at stage 3 (6x7, 9 candles), opening Toad Storm, Crown Toad, Double Hex weight 50 at stage 3 | 798.46x | 1 in 40,161 | Built (0.4.0) |

0.4.0 served shapes (quantiles 10/25/50/75/90/99% and the full acceptance table are in `math/audit/AUDIT.md`,
math 0.4.0; every mode passes `natural_shape_check.py`).

Known limit: with `wincap: 10000`, the 835x `Toadpocalypse Now` buy caps out at `10,000 / 835 ≈ 11.98x` its
purchase price, compressing per-cost volatility (`std = 0.85` per unit of cost vs `1.41` in `Bribe the King`).
Raising `wincap` is a deliberate product/owner decision that requires full 600k-book math regeneration and
re-audit (probe scenarios in `design/excitement_pass/cap_scenarios.py`).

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
| idle | round end | until input | static, 7 px parallax drift | ambient dust, fireflies | unified `<CourtDock>` across demo and RGS: bonus, Royal Petition toggle, credits/balance and last payout, cast amount and arrows, Cast, Autoplay, Turbo | spin press | Built, desktop and portrait (demo & RGS) |
| spin-start | CAST press | 120 ms | none | button squash, crest flash | balance debits | reels moving | Built |
| spin-loop | reels moving | 600 ms base, 250 ms turbo | none | reel blur | none | first stop | Built |
| reel-stop | per reel, 80 ms stagger | 90 ms each | 2 px drop bounce | dust puff on stop | symbols settle | last stop | Built |
| reel-stop anticipation | 3 Hexbooks landed and later reels can still land one | +900 ms per remaining reel | slow push to the board, 3% | rattling books, board dim 30% | remaining reels slow | stop | Built (SDK holds + `hexbookTease` rattle) |
| near-miss beat | anticipation ends with 3 Hexbooks, no trigger | 500 ms (250 ms turbo) | push releases | `deflateBooks` + 250 ms music duck | held frame | resolve | Built (`handlers.ts` `nearMiss`) |
| win-reveal small | win above bet, under 2x | 600 ms | none | cell outline | amount pops in WIN | settle | Built (quiet ladder) |
| win-reveal nice | 2x to 10x | 1.2 s (`700 ms` roll + `500 ms` hold) | none | sparkle on winning cells | `snapSettle` counter (`win_nice` cue) | settle | Built (`handlers.ts` `NICE_WIN`) |
| win-reveal Big Hex | 10x | 2.5 s | 4% push | G2 bronze/gold banner, coin `Shower` | eased roll-up | tap or end | Built (`config.ts` `tiers`) |
| win-reveal Mega Hex | 25x | 1.6 s slice | 6% push | silver banner slam, rays | roll-up upgrades from Big | tap or end | Built (`config.ts` `tiers`) |
| win-reveal Epic Hex | 50x | 1.8 s slice | 8% push, 2 px shake | gold banner, coin/toad shower | upgrade slam | tap or end | Built (`config.ts` `tiers`) |
| win-reveal Croakmancer | 100x and up | 2.0 s slice | 10% push | rainbow banner, G2 burst, Croakus reacts | upgrade slam | tap or end | Built (`config.ts` `tiers`) |
| max-win reveal | 10,000x | 2.6 s slice + 900 ms silence | hold, then push | full burst, red-gold rays | MAX WIN plate | tap | Built (`config.ts` `tiers` `maxWin: true`) |
| feature-trigger 4 Hexbooks | natural 4 | Hexbook takeover | books fly to center | royal seal arrival | sanctuary reveal | Hex Hour intro card | Built (`hexbookEntry` `natural`) |
| feature-trigger 5-6 Hexbooks | natural 5+ | extended takeover | wider pull-back | strong-trigger gold seal + extra orbit | "12 / 15 SPINS" card | intro card | Built (`hexbookEntry` `strong`) |
| feature-trigger bought | buy confirm | direct takeover | direct cut | SKU colour wash (`bribe`, `decree`, `toadpocalypse`) | start state shown (stage, Hoard, candles) | intro card | Built (`hexbookEntry` per-SKU) |
| feature-loop | Hex Hour spin | per spin | per stage | wheel cast, spell VFX, toad drops | SPIN WIN, BONUS TOTAL, SPINS LEFT, candles, Hoard | spins left 0 | Built |
| stage-up | 3/6/9 candles | 2.45 s (1.54 s turbo) | stage-specific (shake, row erupt, red sky) | stage banner + `growPresentationBoard` | +3 spins pop, board grows | next spin (Toad Storm) | Built (`handlers.ts` `stageUp`) |
| feature-exit | spins left 0 | 4 s + Hoard transfer | pull-back | `hoardPayout` TreasuryFlight cash-out (`1320 ms`) | Hex Hour Complete card: total, spins, stage, Hoard | tap | Built (`handlers.ts` `hoardPayout` + `freeSpinEnd`) |
| idle-return | exit card closed | 1 s | settle | none | hall returns | idle | Built |

Counters: SPIN WIN eases in and out per tumble; BONUS TOTAL snaps then settles when a spin win flies in;
big-win roll-up uses an exponential ease with a hold at each tier crossing.

Buy confirm cards: `BonusMenu.svelte` presents four distinct cards (`natural` Hex Hour reference plus the three
purchasable SKUs with dedicated artwork: `B1_bribe_the_king.png`, `B3_royal_decree.webp`, and
`B4_toadpocalypse_now.webp`; `B2_royal_backfire.png` is archived in `art/buy_cards/` while `backfire` stays
omitted from the live 3-buy menu per `bonus-menu.test.ts`). Status: Built.

## Layer 4. Audio

Dual-bank architecture (`config.ts`): public/release builds ship the procedural court score (`court-score.ts`,
`mus_base_loop`, `mus_bonus_l0` + `stage1`–`stage3`, cumulative `mus_bigwin_stage0`–`stage3` stems, and court
SFX); ElevenLabs vendor cues (`assets/src/dev_audio.json`) remain isolated behind `__CROAK_DEV_AUDIO__` for
local/private development only pending licensing clearance (see `docs/LEGAL_REVIEW.md`).

| State | Music bed | One-shot on entry | Loop | Stacking | Status |
| --- | --- | --- | --- | --- | --- |
| idle | base loop continues | none | court ambience | none | Built (procedural court score; vendor bank gated) |
| spin-start | continue | cast press | reel spin loop | over bed | Built |
| reel-stop | continue | stop thud per reel | none | over bed | Built |
| anticipation | duck -6 dB over 300 ms | Hexbook land (pitch up per book) | tease riser loop | riser over ducked bed | Built |
| near-miss | silence 250 ms (`duckMusic(0, 40)`), then bed back | `tease_miss` deflate | none | deliberate silence | Built |
| win small | continue | neutral result | none | over bed | Built |
| win nice | continue | `win_nice` cue | counter ticks | over bed | Built |
| big win tiers | duck -10 dB | `tier_big`–`tier_croakmancer` stingers | cumulative `mus_bigwin_stage0`–`stage3` stems + `bigwin_tick` | stingers stack on build bed | Built |
| max win | cut to silence (`900 ms`) | `tier_max` + `royal_max_impact` | `music_bigwin_max` swell | silence then swell | Built |
| feature trigger | cut base bed | Hex Hour arrival sting (`hexhour_intro` / `freespins_intro`) | none | silence before the slam | Built |
| feature loop | Hex Hour layer by stage (`playStageMusic` synced crossfade) | spell cast, wheel tick, stop | stage percussion | stingers over the layer | Built |
| stage-up | synced layer up (`playStageMusic`) | `stage_up` stinger | none | over bed | Built |
| feature exit | `hexhour_outro` sting, then base loop fades in | total resolve (`vault_key` / `vault_contact`) | none | none | Built |

## Quality gate answers

1. Sound off, one second: the stage is readable from board size, sky grade and candles (Built for stages 0
   to 3), and bought entries show per-SKU colour washes and starting-state chips (`hexbookEntry` + `BonusMenu`).
2. Buy confirm cards: passes — `BonusMenu` ships four distinct cards (`natural`, `bribe`, `decree`,
   `toadpocalypse`) with dedicated artwork (`B1`, `B3`, `B4` plus natural art) and explicit two-step confirmation
   in RGS builds.
3. Mechanics to learn: Royal Hoard, Backfire Candles and toad plates: passes.
4. Anticipation and near-miss audio: passes — `hexbookTease` anticipation plus 500 ms `nearMiss` beat with
   250 ms music silence and `tease_miss` deflate cue.
5. Floor benchmark: passes — two accumulating systems that feed each other (Hoard and Candles), discrete Hex
   Wheel, sticky Crown Toad, four tiers with rule differences, strength-scaled natural takeovers (`natural` /
   `strong`) and per-SKU bought takeovers.

## Remaining release gates

1. Asset release gate: **Passed** — all 227 shipped runtime assets in `assets/manifest.yaml` are owner-approved
   (`status: "final"`, recorded in `art/APPROVALS.md` on 2026-12-20) and pass `packages/asset-pipeline/src/verify.mjs --release`
   with zero errors and zero warnings (enforced by CI).
2. Legal & vendor sign-off (`docs/LEGAL_REVIEW.md`, `game.yaml` `status.legal: LEGAL_REVIEW_PENDING`,
   `real_money_approved: false`): ElevenLabs vendor audio remains excluded from public/release builds via
   `__CROAK_DEV_AUDIO__`; real-money promotion requires written counsel/vendor clearance.
3. Optional cap study: raising `wincap` above `10,000x` for `Toadpocalypse Now` requires owner authorization and
   a full math 0.5.0 regeneration + re-audit (`design/excitement_pass/cap_scenarios.py`).
