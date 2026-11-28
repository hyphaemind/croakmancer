# Croakmancer excitement pass

Status: proposal 1 is done in math 0.3.0/0.3.1; proposals 4, 5 (as Royal Decree), 6 and 7 are done in math
0.4.0 (production run and independent audit, `math/audit/AUDIT.md` section math 0.4.0), plus a stage 3 super
buy (Toadpocalypse Now) and the Double Hex segment; proposals 2, 3 and 8 are open. The diagnosis in section 2
describes math 0.2.2. `LEGAL_REVIEW_PENDING`, `real_money_approved: false`. Every change below needs the owner's decision, a math re-run where marked, and a
fresh independent audit before it ships.

Owner goal: the most replayable slot we can make, built only from honest mechanics. Here that means more
anticipation, escalation, choice and payoff, with no losses disguised as wins, no fake teases or near
misses, no hidden odds changes and no undermining of operator responsible-gaming tools. The reusable rules
behind this pass are in `hyphaemind/slot-studio/docs/EXCITEMENT_DESIGN.md`.

## 1. What the top titles do (public information only)

Patterns are described generically; no art, names or branded mechanics are to be copied.

| Pattern | Public examples and numbers |
| --- | --- |
| Pays-anywhere tumbles with multipliers that only matter in free spins | 6x5 pays anywhere, multiplier symbols only in free spins, 4 scatters for 10 spins, 3 more add 5, max 21,175x.[1] Same title listed at 96.52% RTP and 50% hit frequency by a review site.[2] |
| Running multiplier that accumulates during free spins | 8 to 30 symbols anywhere, multipliers up to 500x, 15 free spins on 4+ scatters, multipliers on winning spins add to a running total.[3] Free spins about 1 in 448 spins; the 25% ante halves that to about 1 in 224.[4] |
| Persistent multiplier spots | Winning cells mark the grid and double up to 128x; in free spins the spots persist for the whole feature; 96.5% RTP, 5,000x, 34.48% hit frequency.[5] A later edition takes spots to x1,024 with a 50,000x cap, 1 in 3.1 hit rate and a published max-win probability of 1 in 10,000,000.[6] |
| Several bonus types and buy tiers with different risk | Three buys at 80x, 200x and 400x leading to three structurally different bonuses (sticky wilds, boosted frequency, collect then showdown); 96.38% RTP, volatility 4 of 5, 12,500x.[7][8] Tiered studios commonly offer 3 to 5 buys where higher tiers guarantee better starting conditions.[11] |
| Super bonus on a rarer trigger, with a guaranteed opening | A super bonus on 4 scatters opens with a guaranteed drop of 7 or more multiplier symbols; an optional 5x-bet mode gives a 10 times higher bonus chance.[9] |
| Tiered bonus by scatter count, top tier not buyable | 3, 4 and 5 scatters open three escalating rounds; the top round guarantees its activator every spin and cannot be purchased; 10,000x, 96.34% RTP.[10] |
| Hold and respin with reset counter and persistent modifiers | Respins reset to 3 on every new symbol; persistent collector and multiplier symbols act every spin; 100,000x, volatility 5 of 5.[12] |
| Retrigger ladder | Every fourth collector retriggers 10 spins and raises the collection multiplier to 2x, 3x, then 10x; 96.71% RTP.[13] |
| Very wide multiplier range | Multipliers 2x to 1,000x on pays-anywhere tumbles, 15,000x max, 96.5% RTP, 100x buy.[14] |
| Ante or feature bet | Usually +25% stake for roughly double the scatter frequency; titles publish a separate RTP for the ante setting.[16] Some publish a different ante RTP, others state it is the same; only the help file tells.[17] |

What the design write-ups and research say about pacing and presentation:

- Hit frequency of modern video slots sits around 20% to 35%; the share of RTP inside the feature is the
  biggest volatility lever, and studios tune against the 200-spin session distribution and the
  time-to-feature distribution.[18]
- Pacing works as tension then release; overselling small wins makes every win feel the same, so many
  games skip win animation under 2x and save the large show for 20x and above.[19]
- Event frequency is the strongest structural predictor of play behaviour, long dead stretches end
  sessions early, and the UK caps spin speed at 2.5 seconds and bans autoplay, turbo and celebration of
  returns at or below stake.[20][27]
- Win tiers must keep the amount readable, and a smaller tier must not borrow the gesture of the largest.[21]
- A free-spins feature only won player preference once it had sounds, animation and a higher win frequency;
  the "free" part did not matter.[23]
- Sound raised arousal and made players overestimate how often they won when losses disguised as wins were
  celebrated.[22] Celebrated sub-stake returns are linked to win overestimation, and Queensland banned
  intentionally designed near misses.[24] Near misses increased motivation to continue, faster next spins
  and higher bets in recent online-slot experiments.[32] Effects are debated in older literature.[25]
- Regulators require that returns at or below total stake get no win sounds or visuals; a brief, distinct
  result sound is allowed.[28]
- Stake Engine games are strictly stateless (no jackpots, gamble, continuation or early cashout).[29] Every
  mode must sit at 96.0% to 96.7% RTP, the max win must be realistically obtainable, the rules must state RTP
  and max win per mode, and buys over 2x need a confirmation.[30]

## 2. Diagnosis with numbers

Sources: production publish files (`math/croakmancer/library/publish_files`, weighted by the lookup tables
as served), `math/audit/out/books_*.csv` from `replay_books.py`, and scratch probes that run the title's own
math through `studio_math.testing.GameHarness` (natural, unweighted). Scripts and raw outputs:
`design/excitement_pass/`. Figures are from those runs; stage reach differs slightly from AUDIT.md because
the lookup tables were re-optimised in the math 0.2.2 run.

### 2.1 Base game: what a 200-spin session feels like

| Metric | Value |
| --- | --- |
| Any win / win above bet | 28.9% of spins / 4.15% of spins |
| Winning non-bonus spins that pay at or below the bet | 86.6% (median non-bonus win 0.6x) |
| Hex Hour | 1 in 300 spins; 48.7% chance within 200 spins (51.3% of sessions see none); median 208 spins to the first |
| Win above 10x | 2.06% of spins, median 33 spins to the first; 21.1% of 200-spin sessions never see a win above 20x |
| Royal Sneeze | 4.55% of spins (about 9 per 200 spins); 31.7% pay anything, 20.4% pay above the bet |
| 3 Hexbooks on the reveal | 2.74% of spins; when no tumble or Fireball follows (2.12% of spins) the trigger chance is 0%; when one follows (0.62%, 1 in 161) it converts 11.9% (1 in 8.4) |

Reading: the base game has a steady drip of sub-stake returns, a sneeze that usually fizzles, and roughly one
real moment (a win above 10x) every 30 or so spins. Every one of those 86.6% sub-stake wins must stay quiet by
rule, which also helps: quiet small wins make real wins land.

### 2.2 Hex Hour value shape: the base bonus is flattened

| Base-triggered Hex Hour | Served (weighted) | Natural (unweighted books) |
| --- | --- | --- |
| Mean | 112.9x | 119.7x |
| Quantiles 10 / 25 / 50 / 75 / 90 / 99% | 59.1 / 80.6 / 107.4 / 132.0 / 172.7 / 247.9x | 37.5 / 51.5 / 76.2 / 123.1 / 217.2 / 851.2x |
| Bonuses paying 500x or more | 1 in 1,524 | 1 in 43 |
| Mean by end stage 0 / 1 / 2 / 3 | 98.8 / 115.6 / 125.9 / 149.5x | 77.3 / 110.5 / 156.2 / 493.1x |
| Stage reach 1 / 2 / 3 | 1 in 1.53 / 5.96 / 29.6 bonuses | 1 in 1.65 / 6.0 / 23.0 bonuses |

This is the main problem. The optimiser serves the base Hex Hour as a near-fixed salary of about 60x to 170x
and removes its tail: reaching stage 3 in the base game is worth about 149x instead of about 493x, so the
candle ladder promises escalation that the served math does not deliver. Stage 3 is also 1 in 8,883 base spins.
The rules and books are honest; the weighting chooses the flat books.

### 2.3 Bought bonuses

| | Bribe the King (120x) | Royal Backfire (315x) |
| --- | --- | --- |
| Served mean | 115.2x | 302.7x |
| Served quantiles 10 / 25 / 50 / 75 / 90 / 99% | 19.2 / 29.4 / 45.6 / 132.7 / 329.4 / 732.3x | 34.3 / 60.3 / 125.2 / 408.5 / 864.1 / 1,749.9x |
| Natural quantiles (probe, 30,000 books) | 37.4 / 50.4 / 74.9 / 121.4 / 210.1 / 747.6x | not probed |
| Ends under 20x | 11.2% served vs 0.43% natural | 2.7% |
| Ends under cost | 73.8% | 70.7% |
| Stage reach 1 / 2 / 3 | 1 in 1.76 / 5.98 / 20.0 | 1 in 1.0 / 1.27 / 2.48 |

The buys have the opposite distortion: the optimiser over-serves tiny results (11.2% of Bribe buys end under
20x, about 26 times the natural rate). The "too many tiny bonuses" complaint is an optimiser artefact, not a rule
problem. The buy menu has two options with a 120x to 315x gap and nothing above.

### 2.4 Inside Hex Hour

| Metric | Base Hex Hour | Bribe | Backfire |
| --- | --- | --- | --- |
| Dead spins (spin win 0) | 29.2% | 29.9% | 35.2% |
| Longest dead streak median / 90% / 99% | 2 / 3 / 5 | 2 / 3 / 5 | 2 / 4 / 6 |
| Bonuses with 4+ dead spins in a row | 6.3% | 6.8% | 13.5% |
| Toads landing on a winning spin | 69.7% | 60.2% | 53.3% |
| Toad Storm spins per bonus | 3.9 | 3.1 | 3.7 |
| Share of bonus win added by toads / by the Hoard | 59% / 18% | 69% / 38% | 80% / 63% |
| Royal Hoard left at bonus end (mean) | 8.4 | 9.8 | 24.6 |
| Retriggers | 1 in 22 bonuses | 3.5% | 6.0% |
| Largest spin's share of the bonus total (median) | 43% | 34% | 44% |

Reading: dead stretches are short, and each dead spin already lights a candle, so dead spins are progress,
not waste; this needs presentation ("No win: +1 candle"), not math. Toads mostly land on wins (53% to 70%),
yet 30% to 47% of toads land on dead spins and only feed a Hoard that is worth nothing at stage 0 and is
lost when the bonus ends. Stage-up spins carry toads only 30.4% of the time, so the moment the board grows has
no guaranteed payoff. Retriggers are rare enough to be invisible.

### 2.5 Presentation gaps found in the frontend code

- The shared `winInfo` handler plays `win_small` and a particle burst on every tumble win, whatever the
  amount (`packages/slot-game/src/handlers.ts`); Croakmancer only scales the burst down. With 86.6% of
  winning base spins at or below the bet, this is a losses-disguised-as-wins risk and must be gated.
- Music has base, Hex Hour and stage 3 layers only (`music_base`, `music_free`, `music_stage3` in
  `config.ts`); stages 1 and 2 change nothing audible.
- Big-win tiers are 10x, 50x, 250x and 1,000x the total bet; with the served base bonus, 0.94% of base Hex
  Hours reach the 250x tier.

## 3. Ranked proposals

RTP stays 96.2% per mode and max win 10,000x for every proposal; the column says whether that holds with no
rebalancing or needs a rebalance (re-weighting or a weight change, then a production run and audit).
Engineering cost: S under a day, M one to three days, L more, for an agent with the factory as it is.

| # | Change | Expected effect | RTP / max win | Cost (math / frontend / art) |
| --- | --- | --- | --- | --- |
| 1 | Serve the natural bonus shape | Base Hex Hour 500x+ from 1 in 1,524 toward 1 in 43 bonuses; stage 3 worth about 490x instead of 149x; Bribe under-20x from 11.2% toward 0.43%, median 45.6x toward about 75x | Unchanged, no rebalance | M / none / none |
| 2 | Win presentation ladder and sub-stake fix | 86.6% of winning base spins become quiet; real wins and tiers stand out; LDW risk removed | Unchanged | none / M / S (audio stems) |
| 3 | Book-gated Hexbook anticipation | Tease 1 in 161 spins converting 1 in 8.4, instead of a 3-Hexbook board that can never trigger (2.12% of spins) | Unchanged | none / S / S |
| 4 | Stage-up ceremony with a guaranteed Toad Storm next spin | Every stage-up pays off visibly; value-neutral when funded by Toad Storm weight 28 to 20 (115.80x vs 116.09x natural), 99% quantile 748x to 860x | Rebalance (wheel weights) | S / M / S |
| 5 | Third buy tier: start at stage 2 with Hoard 10 | New top tier at 380x, median 253x, 99% 1,721x, stage 3 in 77.6% of buys | New mode at 96.2% | M / S / S |
| 6 | Ante mode at 1.25x | Hex Hour 1 in 300 to 1 in 183; bonus within 200 spins 48.7% to 66.5% | New mode at 96.2% | M / S / S |
| 7 | Royal Hoard cash-out at bonus end | Dead-spin toads (30% to 47%) always bank; adds about 7.4% to 8.5% of bonus value to fund | Rebalance (plates or optimiser) | M / M / S |
| 8 | Royal Sneeze: rarer, and it lands | Sneezes paying above bet from 33% to 51% at 1 in 47 spins instead of 1 in 20, same RTP points | Rebalance (chance) | S / S / none |

### 1. Serve the natural bonus shape (base and buys)

- Player feel: Hex Hour can actually explode, and climbing the candles pays: stage 3 becomes the big
  moment it is drawn as. Bought bonuses stop ending at 10x to 20x a tenth of the time.
- Change: optimiser configuration only. Add payout-band `scaling` or split the `freegame` condition into
  payout bands so the served quantiles of the base Hex Hour and of each buy track the natural ones; keep the
  base trigger at 1 in 300 and every RTP condition as is. Acceptance: served vs natural quantiles
  (10/25/50/75/90/99%) and stage means within a stated tolerance, checked by the `cross_mode.py` approach.
- Expected numbers: natural targets are 500x+ in 1 in 43 base bonuses, stage 3 mean about 493x, Bribe
  under-20x 0.43% and median 74.9x. Served values will land near those, scaled so the mean stays 114x
  (base, 0.38 RTP at 1 in 300) and 115.2x (Bribe). Base std (8.92) rises.
- Compliance: no rule change, no hidden change; reduces optimiser distortion that AUDIT.md flagged. Owner
  decision because it changes the served volatility.
- Status (math 0.3.0, owner approved): done with optimiser configuration only (payout-band `scaling` and
  ranking parameters in `game.yaml`; books byte-identical to 0.2.2). Served vs natural, from
  `math/audit/AUDIT.md` section "math 0.3.0: natural bonus shape": base Hex Hour passes every target
  (quantiles 36.9 / 47.3 / 75.5 / 112.3 / 190.6 / 776.3x vs natural 37.5 / 51.5 / 76.2 / 123.1 / 217.2 /
  851.2x; 500x or more 1 in 57 bonuses; stage 3 mean 524.5x vs 493.1x). Royal Backfire passes every target.
  Bribe the King passes all but the median: 60.9x served vs 74.7x natural (-18.5%, target +-15%); under 20x
  0.87% (was 10.87%). The SDK optimiser is random, so the shape must be re-checked after every production
  run (`math/audit/natural_shape_check.py`); the deterministic fix is natural weighting with a solved wincap
  share, which needs a factory feature and an owner decision (AUDIT.md, gap and options).

### 2. Win presentation ladder and the sub-stake fix

- Player feel: small returns are calm and informative, real wins are loud, and the bonus total rolls up in
  beats the player can follow.
- Change (frontend): per-tumble highlight with a neutral tick only; win sound and particles only once the
  running spin win from the book exceeds the total bet (`updateTumbleWin` amount); keep the 10/50/250/1,000x
  tiers, add a roll-up whose duration scales with the tier, tap to skip, and a clear count into BONUS TOTAL.
  This change belongs in the shared `winInfo` handler so every title gets it.
- Compliance: fixes the only LDW risk found. Celebration strictly above total bet, a brief distinct result
  sound below.[28]

### 3. Book-gated Hexbook anticipation

- Player feel: when the game leans in on three Hexbooks, it means something.
- Change (frontend only): keep the SDK `anticipation` reel holds during the reel stop (real, still-unresolved
  reels). After the reveal, raise the tease only when 3 Hexbooks are on the board and the book's next event
  is a tumble or a Fireball; escalate the sound per Hexbook that drops in; resolve immediately otherwise.
- Numbers: about 1 tease per 161 spins with an 11.9% payoff, instead of a post-reveal tease on boards that
  cannot trigger.
- Compliance: anticipation from the real outcome only; never on a final board that cannot trigger.

### 4. Stage-up ceremony with a guaranteed Toad Storm

- Player feel: each candle threshold is a ceremony (banner, board growth, a new music layer per stage) and
  the next spin always opens with toads, so the player sees the stage pay off.
- Change: rule "the spin after a stage-up always casts Toad Storm"; fund it with Hex Wheel weights
  fireball 22, transmute 22, toadStorm 20, dud 36 (from 28/28). Probe (30,000 and 20,000 natural Bribe
  books): unfunded 149.50x (+28.8%); funded 115.80x vs 116.09x baseline; bonuses with no multiplied win
  6.25% to 8.57% (the trade-off); weight 22 gives 122.72x if a small reprice is preferred. Add `mus_bonus_l1`
  and `mus_bonus_l2` layers.
- Compliance: a fixed, disclosed rule; RNG unchanged otherwise; rules text and Hex Wheel weights must be
  updated.
- Status: done in math 0.4.0. The produced wheel is not the funding above: Dud-heavy wheels (36 of 100 here,
  83 of 200 in an interim 0.4.0 build) read as broken, so the wheel is Fireball, Transmute, Toad Storm and Dud
  at 25% each and the guaranteed Toad Storm, the Hoard cash-out and Double Hex are paid for by fewer toads per
  storm and smaller plates. Natural Bribe the King probe 115.397x (60,000 books) vs 116.38x in 0.3.1
  (`design/excitement_pass/out/ladder_probe.jsonl`, tags `baseline_031` and `w040_bribe`).

### 5. Third buy tier: start at stage 2 with Hoard 10

- Player feel: a premium choice with the big board from spin one and a likely Toadpocalypse.
- Change: new mode (same FR strips, 10 spins, stage 2, 6 candles, Hoard 10). Probe: natural mean 365.26x,
  price 365.26 / 0.961 = 380x; quantiles 75.4 / 129.1 / 253.0 / 473.8 / 784.6 / 1,720.7x; stage 3 in 77.6%;
  22.6% end under 120x. Max-win odds follow the wincap condition: rtp 0.0008 gives 1 in 32,895 buys, inside
  the owner's 1 in 30,000 to 1 in 500,000 range. Alternatives probed: stage 2 with Hoard 0 at 233.7x
  (price about 245x, sits oddly below Royal Backfire), stage 3 start at 269.3x (price about 280x, tight: 16.6%
  under 120x).
- Compliance: own RTP 96.2% stated in rules, cost far below 50,000x, purchase confirmation.[30]
- Status: done in math 0.4.0 as Royal Decree: 10 spins at stage 2 with Hoard 15 and heavier plates from stage
  3, priced at 645x from its natural mean; Toadpocalypse Now (7 spins at stage 3, opening Toad Storm, Crown
  Toad) sits above it at 835x. Served figures: `math/audit/AUDIT.md`, math 0.4.0.

### 6. Ante mode at 1.25x

- Player feel: an opt-in, clearly priced "more Hex Hours" setting.
- Change: new 1.25x mode on BR0 with the base trigger served nearer its natural rate. Arithmetic with base
  spins at 0.586 and the bonus at 112.9x: 0.962 x 1.25 - 0.586 = 0.6165 RTP for the bonus, so Hex Hour 1 in
  183 (not 1 in 150). The natural trigger is already 1 in 180 (AUDIT natural probe), so no new strips are
  needed. A true doubling to 1 in 150 would need a 1.39x cost. Chance of a Hex Hour within 200 spins: 66.5%
  vs 48.7%.
- Compliance: separate mode, separate RTP in rules, labelled by its real effect (about 1.6 times the trigger
  rate), never "double" unless it is.[16][17]
- Status: done in math 0.4.0 as Royal Petition (1.25x); served Hex Hour 1 in 183.99 spins, base spins and
  Hex Hour value as in base (`math/audit/AUDIT.md`, math 0.4.0).

### 7. Royal Hoard cash-out at bonus end

- Player feel: toads that land on dead spins are banked, not lost; the Hoard counter is always worth
  watching and acts as a natural floor.
- Change: at Hex Hour end the Royal Hoard pays its value x the base bet. Cost from the books: mean end Hoard
  8.4 (base), 9.8 (Bribe), 24.6 (Backfire), that is 7.4%, 8.5% and 8.1% of the mean bonus. Fund it by
  lowering plate weights or by the optimiser; probe the exact weights before production.
- Compliance: disclosed rule; the payout is in the book. A separate minimum-win floor is not needed after
  proposal 1 (natural Bribe under-20x is 0.43%); if wanted, a 20x floor costs 0.40% of the Bribe price.
- Status: done in math 0.4.0 (hoardPayout event), funded with the smaller plates and toad counts above.

### 8. Royal Sneeze: rarer, and it lands

- Player feel: today about 9 sneezes per 200 spins, two thirds of which (natural) fizzle. The owner's
  "more frequent but smaller" idea would make that worse; the data supports the opposite.
- Change: Transmute turns the most common low on the board (ties random) instead of a random present low;
  chance 5% to 2.12% (1 in 47) to keep the 5.40 RTP points (paired probe, 400,000 boards). Sneezes paying
  above bet 33.3% to 51.4%. Trade-off: sneezes paying above bet per 200 spins 3.33 to 2.18, those above 5x
  0.82 to 0.76, so this is a feel choice (fewer fizzles, similar big moments), not more value.
- Compliance: rule written in the rules; the spell still fires at random.

### Considered and not recommended

- Retrigger ladder (+5 Hoard per retrigger): +2.4x natural value only, retriggers are 1 in 22 bonuses.
  Revisit only with a more visible retrigger.
- Session goals or meters that carry value between bets: not allowed (stateless).[29] Cosmetic, informational
  history (features seen, best win this session) is fine; no streaks, no "come back" rewards, no prompts to
  keep playing.

## 4. Next steps (owner decisions, one at a time)

1. Proposal 1 (math only, largest effect, no rule change): done in math 0.3.0; open owner decision on the
   Bribe the King median gap (accept, or add natural weighting to the factory).
2. Proposals 2 and 3 (frontend only; 2 is a compliance fix for every title).
3. Proposal 4, then 5, 6, 7 and 8 as a math version bump with a new production run, audit and rules text.

## Sources

[1] https://chr-cdn.pragmaticplay.fun/2019/02/Game-overview-Sweet-Bonanza-compressed-1.pdf (Pragmatic Play, Sweet Bonanza game overview (PDF))
[2] https://www.aboutslots.com/casino-slots/sweet-bonanza-slot-review (AboutSlots, Sweet Bonanza review)
[3] https://www.pragmaticplay.com/en/games/gates-of-olympus (Pragmatic Play, Gates of Olympus)
[4] https://www.playojo.com/slots/gates-of-olympus (PlayOJO, Gates of Olympus facts)
[5] https://www.olbg.com/slots/games/sugar-rush (OLBG, Sugar Rush review)
[6] https://www.bigwinboard.com/sugar-rush-super-scatter-pragmatic-play-slot-review (Bigwinboard, Sugar Rush Super Scatter review)
[7] https://hacksawgaming.com/games/wanted-dead-or-a-wild (Hacksaw Gaming, Wanted Dead or a Wild)
[8] https://slot.report/en/slots/wanted-dead-or-a-wild (slot.report, Wanted Dead or a Wild review)
[9] https://www.hacksawgaming.com/games/chaos-crew-2 (Hacksaw Gaming, Chaos Crew 2)
[10] https://www.hacksawgaming.com/games/le-bandit (Hacksaw Gaming, Le Bandit)
[11] https://spinhunter.co.uk/hacksaw-gaming-slots (SpinHunter, Hacksaw Gaming slots overview)
[12] https://roshtein.com/slots/relax-gaming/money-train-3 (Roshtein, Money Train 3 review)
[13] https://luck-casinos-uk.com/big-bass-bonanza (Big Bass Bonanza guide (luck-casinos-uk))
[14] https://betsrank.com/en/slots/starlight-princess-1000 (BetsRank, Starlight Princess 1000)
[16] https://roshtein.com/news/category/gambling/ante-bet-in-slots (Roshtein, What is an ante bet)
[17] https://www.bets.io/blog/ante-bet-slots-explained (bets.io, Ante bet slots explained)
[18] https://girogames.com/blog/slot-volatility-explained-how-studios-tune-it (Giro Games, Slot volatility explained)
[19] https://www.gamedeveloper.com/design/the-hidden-complexity-of-video-slot-games (Game Developer, The hidden complexity of video slot games)
[20] https://crocogames.com/articles/event-frequency-session-design (CROCO Games, Event frequency and session length)
[21] https://uncrop.games/blog/big-win-tiers (Uncrop Games, Big-win tiers in slot games)
[22] https://link.springer.com/article/10.1007/s10899-013-9391-8 (Dixon et al., The impact of sound in modern multiline video slot machine play (J Gambl Stud))
[23] https://link.springer.com/article/10.1007/s10899-016-9630-x (Taylor et al., Realistic free-spins features increase preference for slot machines (J Gambl Stud))
[24] https://link.springer.com/article/10.1007/s10899-017-9688-0 (Barton et al., The effect of losses disguised as wins and near misses: a systematic review (J Gambl Stud))
[25] https://link.springer.com/article/10.1007/s10899-019-09891-8 (Pisklak et al., The near-miss effect in slot machines: a review (J Gambl Stud))
[27] https://www.gamblingcommission.gov.uk/news/article/gambling-commission-announces-package-of-changes-which-make-online-games (UK Gambling Commission, online games design package)
[28] https://www.gamblingcommission.gov.uk/consultation-response/online-games-design-and-reverse-withdrawals/summary-of-responses-prohibiting-effects-that-give-the-illusion-of-false (UK Gambling Commission, prohibiting false-win effects (consultation response))
[29] https://stakeengine.org/docs/approval-guidelines (Stake Engine, approval guidelines: core requirements)
[30] https://tryvolt.app/resources/stake-engine/stake-engine-requirements (Volt, Stake Engine requirements summary)
[32] http://greo.ca/Modules/EvidenceCentre/files/Palmer%20et%20al%20%282024%29_The%20near-miss%20effect%20in%20online%20slot%20machine_final.pdf (GREO summary of Palmer et al. (2024), near-miss effect in online slots)
