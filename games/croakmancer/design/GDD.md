# Croakmancer - Game design document

Status: in development (math v0.4.0). `LEGAL_REVIEW_PENDING`, `real_money_approved: false`. Development-only
until the owner approves it for real money.

Design source: hyphaemind/toadally-miscast `docs/ART_BRIEF_croakmancer.md` section 12 (12.1 concept, 12.3
features, 12.4 bonus flow, 12.8 math notes). This document is the math-side specification; the rule
interpretations marked **(interpretation)** fill gaps in the brief and need the owner's confirmation.

## Pitch
Pixeldorf has been ruled for 43 years by a toad nobody noticed was a toad, and every spell in the kingdom now
makes toads. Scatter pays with tumbles in the base game; in Hex Hour every spin opens with a spell, Hex Toads
multiply wins or feed the Royal Hoard, and dead spins light the Backfire Candles that grow the board.

## Board and mechanic
- Board: 6 reels x 5 rows; Hex Hour grows it to 6x6 (stage 2) and 6x7 (stage 3) from the next spin.
- Win evaluation: scatter pays (SDK `Scatter`), 8+ of one paying symbol anywhere; winners tumble away and
  new symbols drop from the reel strip (SDK padded tumble). Hexbooks (S) and Hex Toads (T) never pay or tumble.
- Reel sets: `BR0` base 6x5; `FR5`, `FR6`, `FR7` Hex Hour strips for 6x5, 6x6 and 6x7 (base game Hex Hour
  and Bribe the King); `FB5`, `FB6`, `FB7` Royal Backfire strips for the same three sizes (same symbols and
  pays, more premium weight); `WCAP` max-win search strips (wincap distributions only). The distribution's
  `stage_reels` picks the set from the current board size.

### Royal Sneeze (base game)
On 5% of base reveals (`mechanics.royal_sneeze.chance`, base mode only), after the reveal and before the first
evaluation, Croakus casts Fireball or Transmute (1:1):
- **Fireball**: every low symbol (L1-L5) on the board burns; the gaps tumble in from the strip.
- **Transmute**: one low type present on the board (uniform among the present ones) becomes one premium
  (weights H1:H2:H3:H4:H5 = 1:2:3:4:5) everywhere, in place **(interpretation: type chosen among lows on the board)**.

The scatter tease (3 visible Hexbooks) is frontend presentation of the reveal; it has no math.

### Hex Hour (free spins)
- 4 / 5 / 6+ Hexbooks: 10 / 12 / 15 spins, counted on the board after the last tumble of the base spin:
  Hexbooks that drop in with tumbles or a Royal Sneeze Fireball count, also to complete a trigger from 3 or
  fewer on the reveal (every count up to 30 is listed). Since math 0.2.1 the base `freegame` criteria draws
  unforced reveals (`natural_trigger`), so these triggers are in the books (math/audit/AUDIT.md).
- 3+ Hexbooks at the end of a Hex Hour spin: +5 spins (every count up to 42 is listed).
- Spin flow (brief 12.4): reveal on the stage's board -> Hex Wheel spell -> wins and tumbles -> Hex Toads
  (multiply, or to the Royal Hoard on a dead spin) -> Backfire Candle on a dead spin -> stage up -> retrigger check.

### Hex Wheel (every Hex Hour spin)
Math 0.4.0 weights (out of 200 normal segments; 0.3.1 was 44 / 44 / 56 / 56):

| Spell | Weight | Effect |
|---|---|---|
| Fireball | 50 | as in the base game |
| Transmute | 50 | as in the base game |
| Toad Storm | 50 | N Hex Toads (N = 1/2/3 at weights 80/17/3; 0.3.1: 1/2/3/4 at 60/27/10/3), N = max(N, stage minimum); each lands on a distinct cell that is neither a Hexbook nor a toad, replaces its symbol and carries a plate 2/3/5/10/25/50/100 at weights 1120/520/220/50/10/3/1 (0.3.1: 420/260/150/50/10/3/1) |
| Dud | 50 | nothing (the candle still lights if the spin is dead) |
| Double Hex | 6 / 8 / 12 / 16 at stage 0 / 1 / 2 / 3 (on top of the 200) | two different spells, never Dud: Fireball + Toad Storm (2), Transmute + Toad Storm (2), Fireball + Transmute (1), always resolved Fireball, then Transmute, then Toad Storm, so toads land on the burned or transmuted board |

Every normal segment is 25%: Dud lands on at most 1 spin in 4 and Toad Storm on at least 1 in 4. The extra
Toad Storms and the new rules below are paid for by fewer toads per storm and smaller plates, so a naturally
triggered Hex Hour is worth the same as in math 0.3.1 (probe in `math/audit/AUDIT.md`, math 0.4.0).

Hex Hour rules added in math 0.4.0:
- **Guaranteed Toad Storm after a stage-up**: the spin right after every stage-up casts Toad Storm without a
  wheel draw (spellCast `guaranteed: true`). Stage 3 drops at least 2 toads, as always.
- **Royal Hoard cash-out**: when Hex Hour ends (last spin played, win cap not reached), the Royal Hoard pays
  its value x the base bet (hoardPayout), truncated at the win cap.
- **Crown Toad** (Toadpocalypse Now only): the first Toad Storm crowns its biggest toad (highest plate; ties:
  lowest reel, then lowest row). The Crown Toad stays on its cell for the rest of the bonus and covers the
  symbol drawn there on every reveal; like every Hex Toad it never pays, burns or tumbles away and only slides
  down when symbols below it tumble away. Its plate joins every winning spin's toads (so the Royal Hoard
  applies to every winning spin); on a dead spin it stays and does not feed the Hoard.

### Hex Toads and the Royal Hoard
- Toads stay on the board for the whole spin (they fall with gravity during tumbles).
- **Winning spin**: after the last tumble, spin win x (sum of plates + Royal Hoard if stage >= 1). The
  Royal Hoard only adds when at least one toad is on the winning spin, and it is not spent
  **(interpretation of "adds to every later winning spin's Hex Toads")**.
- **Dead spin** (spin win 0): the toads' plates are added to the Royal Hoard.
- Royal Hoard and candles live within one Hex Hour (one round).

### Backfire Candles
| Stage | Charges | Reward |
|---|---|---|
| 1 Backfire | 3 | +3 spins; the Royal Hoard adds to every later winning spin's Hex Toads |
| 2 Toadquake | 6 | +3 spins; board 6x6; Royal Hoard x2 (once) |
| 3 Toadpocalypse | 9 | +3 spins; board 6x7; every Toad Storm drops at least 2 toads |

Every dead Hex Hour spin lights one candle; the meter stops at 9 **(interpretation)**.

### Win cap
10,000x the base bet per round (`math.wincap`). When reached the round ends (SDK `wincap` event).

## Symbols and paytable
Scatter pays in multiples of the base bet (game.yaml `symbols`):

| Symbol | 8-9 | 10-11 | 12+ |
|---|---|---|---|
| H1 King Croakus the Unblinking | 10 | 25 | 50 |
| H2 Ignatia Soot | 4 | 10 | 25 |
| H3 Grimsby the Necromancer | 3 | 6 | 15 |
| H4 Old Mossbeard | 2 | 4 | 12 |
| H5 Gerald | 1.5 | 3 | 10 |
| L1 Red Potion | 1 | 2 | 8 |
| L2 Blue Potion | 0.8 | 1.5 | 6 |
| L3 Green Potion | 0.6 | 1.2 | 5 |
| L4 Scroll | 0.5 | 1 | 4 |
| L5 Rune Stone | 0.4 | 0.8 | 3 |

S Hexbook (scatter, no pay), T Hex Toad (multiplier carrier, Hex Hour only, never on reel strips).

## Bet modes
Math 0.4.0 (prices from each bonus's natural mean / its freegame RTP share, rounded to 5x):

| Mode | Cost | Start |
|---|---|---|
| `base` | 1x | base game; Hex Hour on 4+ Hexbooks |
| `ante` (Royal Petition) | 1.25x | base game with Hex Hour served more often; same pays, spells and Hex Hour rules |
| `bribe` (Bribe the King) | 120x | 10 spins at stage 0, Royal Hoard 0 |
| `backfire` (Royal Backfire) | 405x (0.3.1: 315x) | 10 spins at stage 1 (3 candles lit), Royal Hoard 5, own strips FB5/FB6/FB7 |
| `decree` (Royal Decree) | 645x | 10 spins at stage 2 (6x6, 6 candles lit), Royal Hoard 15; from stage 3 heavier plates (2/3/5/10/25/50/100 at 300/250/200/120/40/15/5) |
| `toadpocalypse` (Toadpocalypse Now) | 835x | 7 spins at stage 3 (6x7, 9 candles lit), Royal Hoard 0, opens with a guaranteed Toad Storm whose biggest toad becomes the Crown Toad; Double Hex weight 50 at stage 3 (1 spin in 5); plates 2/3/5/10/25 at 300/260/220/150/70 |

Bought bonuses play their fixed spin count (the entry reveal shows exactly 4 Hexbooks; extra Hexbooks added by
its tumbles do not change the count). Royal Sneeze does not fire on the bought entry reveal.

## Math targets
- RTP 96.2% every mode (to be confirmed), max win 10,000x, volatility high.
- Stage reach per bonus from stage 0: about 1 in 2 (stage 1), 1 in 6 (stage 2), 1 in 25 (stage 3).
- Development profile: unoptimised; see `artifacts/croakmancer/math/development/` (math-report.md and
  mechanics.md from `math/mechanics_report.py`).

### Calibration record (math 0.1.0, before the first simulation run)
Reel-strip weights and Hex Wheel weights were set with a scratch natural-stats probe (GameHarness, no
optimiser) so that the optimiser starts from plausible natural values. Final probe values: base game
without bonus RTP 0.59, hit 1 in 2.87 (5,000 spins); 4+ Hexbooks on a BR0 reveal 1 in 341; Bribe the King
average 119.3x over 4,000 bonuses with stage reach 1 in 1.7 / 6.0 / 23.8; Royal Backfire average about 228x.
Dead-spin rate per Hex Hour spin: about 0.29 on 6x5 and 0.37-0.40 on 6x6.

Gap found in math 0.1.0: Royal Backfire's natural value (about 0.76-0.80 of its 300x cost) was well below the
96.2% target while Bribe the King was above it (about 1.2), because both shared one Hex Hour configuration.
The owner chose a dedicated Royal Backfire reel set with price and rules unchanged (math 0.2.0, below).

### Production run (math 0.1.0, 2026-11-25, 100,000 books per mode, SDK optimiser)
`studio math croakmancer --profile production`: critical tests PASS, 0 failed non-critical risk classes, every
mode at RTP 96.2000% (artifacts/croakmancer/math/production/math-report.md, mechanics.md). Weighted stage
reach in Bribe the King: 1 in 1.8 / 6.7 / 26.1. The optimiser lifted Royal Backfire from a natural 229.63x to
288.60x average by re-weighting (its max win becomes 1 in 8,333 buys, from the `wincap` rtp 0.004 condition),
which is the gap described above; Bribe the King was lowered from a natural 116.13x to 96.20x. Superseded by
math 0.2.0.

### Royal Backfire reel set (math 0.2.0, 2026-11-25)
Owner decision: Royal Backfire gets its own strips; price (300x), rules, symbols, pays and Hex Wheel weights are
unchanged. `FB5`/`FB6`/`FB7` keep the FR5/FR6/FR7 lengths, low-symbol weights, Hexbook weights, spacing and
stack runs and raise the premium weights (FB5 H1-H5 6/7/8/9/10 instead of 3/4/5/6/7; FB6 10/10/11/12/13
instead of 5/6/7/8/9; FB7 8/9/10/11/12 instead of 4/5/6/7/8). More premium symbols spread the board over
more symbol types, so Royal Backfire spins are dead more often: more candles, larger boards and a larger
Royal Hoard, plus higher premium pays when they connect. Base game Hex Hour and Bribe the King still use
FR5/FR6/FR7; BR0, FR5-FR7 and WCAP regenerated byte-identical (per-set seeds).

### Buy prices (math 0.2.2, 2026-11-25)
Owner decision after the audit (math/audit/AUDIT.md flag 2): price each buy at its natural value so the
optimiser serves the bought bonus like a natural one instead of shifting weight to low results. Natural
(unweighted) bonus means: Bribe the King 116.2x, Royal Backfire 304.9x. Prices: Bribe the King 100x -> 120x
(freegame target 0.96 x 120 = 115.2x), Royal Backfire 300x -> 315x (0.961 x 315 = 302.7x). Rules, reels,
pays and books are unchanged; only the optimiser weights change. Max-win odds follow wincap rtp x cost /
10,000: Bribe 1 in 41,667, Backfire 1 in 31,746.

Calibration (scratch GameHarness probe, unweighted Royal Backfire `freegame` books; target 300 x 0.962 =
288.6x +-15%): FR strips 233.55x (8,000 books); premium weights x1.5 266-277x; chosen recipe 303.5x pooled
over 40,000 books. Development profile: 297.26x over 1,996 natural books.

The max-win odds of a mode are set by the optimiser's `wincap` condition, not by the reels: its search fence
holds every 10,000x book and receives `rtp` of the return, so the odds per buy are rtp x cost / 10,000.
Royal Backfire's condition went from 0.004 (1 in 8,333 buys) to 0.001 (1 in 33,333 buys) to meet the owner's
range of 1 in 30,000 to 1 in 500,000; its `freegame` condition went from 0.958 to 0.961 so the total stays
at 0.962.

### Production run (math 0.2.0, 2026-11-25, 100,000 books per mode, SDK optimiser)
`studio math croakmancer --profile production` (702.9 s): critical tests PASS, 0 failed non-critical risk
classes, every mode at RTP 96.2000%. Max-win odds: base 1 in 5,000,002, Bribe the King 1 in 50,000, Royal
Backfire 1 in 33,333. Royal Backfire natural average 304.53x (99,796 non-wincap books), lowered to 288.60x by
the optimiser; stage reach natural 1 in 1.0 / 1.2 / 2.3, weighted 1 in 1.0 / 1.3 / 2.5 (0.1.0: natural
1 in 1.0 / 1.7 / 4.3, weighted 1 in 1.0 / 1.6 / 3.6). Base and Bribe the King books are byte-identical to the
0.1.0 run (same book hashes in run-manifest.json); Bribe the King natural 116.13x, stage reach natural
1 in 1.7 / 6.3 / 25.2, weighted 1 in 1.8 / 6.6 / 27.4. The optimiser is not deterministic, so their lookup
weights differ slightly from 0.1.0 (std base 8.77 vs 9.00, Bribe the King 1.28 vs 1.38) at the same RTP and
max-win odds. These weights are not approved: the owner still has to confirm the RTP target and the rule
interpretations.

### Math audit and production run (math 0.2.1, 2026-11-25)
Independent audit: `math/audit/AUDIT.md` (independent replay of every production book, natural probe,
RTP/optimiser/compliance analysis). Bug fixed: the base `freegame` criteria forced 4/5/6 Hexbooks onto the
entry reveal (SDK `force_special_board`), so no published base round ever triggered Hex Hour with Hexbooks
that dropped in with tumbles or a Fireball, although the rules count them and an independent natural
simulation puts them at 47% of natural triggers. The criteria now draws unforced reveals and repeats until
Hex Hour triggers (`extra.natural_trigger`, `game_executables.draw_board`). Base mode regenerated
(`studio math croakmancer --profile production --modes base`): RTP 96.2000%, hit 1 in 3.46, std 8.92, max
win 1 in 5,000,002; Bribe the King and Royal Backfire publish files unchanged (same sha256). Open balance
points for the owner (natural trigger rate 1 in 180 against the optimiser's 1 in 300, Bribe the King
priced below its natural value, inverted max-win tail) are in AUDIT.md section 8.

### Deterministic bonus shape (math 0.3.1)

Players now receive the natural simulated bonus distribution with a single smooth adjustment per criterion
for the required mean. Max-win rounds retain their own probability budget. This changes lookup weights,
not books, prices, rules or the RTP split. A 150x capped tilt for the base Hex Hour limits the change to
its tail; the two buys use log(1 + payout). Bribe the King's natural and served median comparison is now
`| 50% quantile | 74.7x | 74.4x | -0.4% | +-15% | PASS |`. All three modes meet the acceptance targets;
the largest base quantile difference is the 90th percentile, not a failed median. Non-feature wins in base
also follow a tilted natural distribution rather than the SDK-ranked weights. See `math/audit/AUDIT.md`
for the production and acceptance tables. Development only, `LEGAL_REVIEW_PENDING`.

### Natural bonus shape (math 0.3.0, 2026-11-25)
Owner decision (`design/EXCITEMENT_PASS.md` proposal 1): serve the base Hex Hour and both buys in the shape
of the natural books. Only the optimiser configuration changed: payout-band `scaling` on the `freegame`
criteria of every mode (23 / 22 / 24 bands, calibrated offline with the pinned optimiser binary against the
natural band shares, tilted to the fence mean the conditions fix) and the ranking parameters (base over 20
and 50 spins; buys at `pmb_rtp` 0.962 over 50/100/200 buys; `num_show` 80 for Bribe the King). Conditions,
rules, reels, pays and books are unchanged (book hashes equal to 0.2.2). Production: one full run plus two
Bribe-only re-optimisations (`--skip-sims`); RTP 96.2000% in every mode, Hex Hour 1 in 300, base hit rate
1 in 3.46, max-win odds unchanged, base std 8.85 -> 13.93. Served vs natural (`math/audit/AUDIT.md`, math
0.3.0 section): base Hex Hour and Royal Backfire meet every target (quantiles within +-15%, 99% within
+-25%, stage means within +-15%, under-20x share within 1 point); Bribe the King misses only the median
(60.9x vs 74.7x, -18.5%). The SDK optimiser is random, so re-check the shape after every production run
with `math/audit/natural_shape_check.py`.

## Book events
Order inside one Hex Hour spin:
`updateFreeSpin` -> `reveal` -> `spellCast` (+ `tumbleBoard` for a Fireball with burned cells, or `toadDrop`
for a Toad Storm) -> (`winInfo` -> `updateTumbleWin` -> `tumbleBoard`)* -> `toadMultiply` (winning spin with
toads) or `toadToPond` (dead spin with toads) -> `setWin` (if won) -> `setTotalWin` -> `meterCharge` (dead
spin) -> `stageUp` (at 3/6/9) -> `freeSpinRetrigger` (3+ Hexbooks).
Math 0.4.0: a Double Hex is two `spellCast` events (`combo: true`, `comboIndex` 0 and 1); the spin after a
`stageUp` (and the Toadpocalypse Now opening spin) casts `spellCast` toadStorm with `guaranteed: true`; in
Toadpocalypse Now `crownToad` (phase `crowned`) follows the first `toadDrop` and `crownToad` (phase `held`)
follows every later `reveal`.
Bonus entry: `freeSpinTrigger` -> `hexHourStart`; end: `hoardPayout` + `setTotalWin` (Royal Hoard above 0, cap
not reached) -> `freeSpinEnd`; round: `finalWin` (+ `wincap`).
Base spin: `reveal` -> optional Royal Sneeze `spellCast` (+ `tumbleBoard`) -> wins/tumbles -> `setWin` -> `setTotalWin`.

Custom event schemas (the frontend contract): `events/*.schema.json`; TypeScript types and guards:
`frontend/src/game/events.ts`; handler stubs: `frontend/src/game/handlers.ts`. All positions use SDK
padded rows (row 1 = first visible row), up to row 7 on the 6x7 board.

Frontend gap: the shared `ReelSet` (packages/slot-pixi) has a fixed row count; stage 2/3 reveals carry 8/9
symbols per column (rows + 2 padding). Dynamic rows are a candidate for packages/.

## Audio
See the art brief section 12.6 (orchestral fantasy with comedy stingers).

## Rules text
Player-facing rules (en), math 0.4.0. Social wording is applied by the frontend copy.

- Eight or more matching symbols anywhere on the board win. Winning symbols tumble away and new ones drop in.
- Royal Sneeze: on some base spins King Croakus sneezes a Fireball (every potion, scroll and rune stone
  burns) or a Transmute (one low symbol type turns into one character symbol).
- Four, five or six or more Hexbooks start Hex Hour with 10, 12 or 15 spins. Three or more Hexbooks on a Hex
  Hour spin add 5 spins.
- Every Hex Hour spin opens with the Hex Wheel: Fireball, Transmute, Toad Storm or Dud, each on one segment in
  four, plus a Double Hex segment that casts two spells (Fireball, Transmute, Toad Storm; never Dud) and grows
  with each stage.
- Toad Storm drops Hex Toads carrying plates from 2x to 100x. On a winning spin the spin win is multiplied by
  the sum of the plates (plus the Royal Hoard from stage 1). On a spin without a win the plates go to the
  Royal Hoard.
- Every spin without a win lights a Backfire Candle. 3, 6 and 9 candles reach Backfire, Toadquake and
  Toadpocalypse: +3 spins each, Toadquake grows the board to 6x6 and doubles the Royal Hoard, Toadpocalypse
  grows it to 6x7 and every Toad Storm drops at least 2 toads. The spin after every stage-up always casts a
  Toad Storm.
- When Hex Hour ends, the Royal Hoard pays its value times the bet.
- Royal Petition: the base game at 1.25x the bet, with Hex Hour more frequent. Pays and rules are unchanged.
- Bonus buys: Bribe the King (10 spins from the start), Royal Backfire (10 spins from Backfire with Royal
  Hoard 5), Royal Decree (10 spins from Toadquake with Royal Hoard 15) and Toadpocalypse Now (7 spins from
  Toadpocalypse, opening with a Toad Storm whose biggest toad becomes the Crown Toad, which stays for the rest
  of the bonus and adds its plate to every winning spin).
- Maximum win: 10,000x the bet per round. When it is reached the round ends.
- All outcomes are decided before the round is shown; animations do not change them.
