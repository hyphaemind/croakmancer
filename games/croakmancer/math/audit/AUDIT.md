# Croakmancer math audit

## Math 0.4.0: production lookup tables after the final reprice

The six production modes validated at 96.2000% RTP. After repricing Toadpocalypse Now to 835x, the saved per-book replay CSV still held its previous weights. The shape checker correctly rejected that input. Regenerated it by independently replaying the final lookup against the production books (`replay_books.py --modes toadpocalypse`): 100,000 checked, 100,000 passed, zero failures. With that CSV, `natural_shape_check.py` returned `all modes: PASS`. `compliance_check.py` returned `CRITICAL: PASS`. These are local development checks, not release approval.

Price is not volatility. Production standard deviation per unit of cost is 1.41 for Bribe the King, 1.17 for Royal Backfire, 0.89 for Royal Decree and 0.85 for Toadpocalypse Now. The top buy exceeds five times its own cost in 0.48% of buys, compared with 1.74% for Bribe. The premium modes guarantee different starting mechanics; do not describe them as more volatile on the basis of their higher prices. Source: `buy_ladder.py`, `out/buy_ladder.json` and the production `math-report.md`.

## Earlier audits

Independent audit of rules, production books, RTP, optimiser effects and Stake Engine compliance.
Evidence is in `out/` (logs and JSON written by the scripts in this folder; per-book CSVs are regenerated
and not versioned). Status stays `LEGAL_REVIEW_PENDING`, `real_money_approved: false`.

## Result

| Check | Result | Evidence |
| --- | --- | --- |
| Independent replay of every production book (own checker, no game code) | 300,000 books, 0 failures | `out/replay_full.log`, `out/replay_base_postfix.log` |
| RTP from lookup tables | 96.200000% in base, bribe and backfire | `out/analysis.log` |
| Hex Wheel, toad count, plate and Transmute draws vs design weights | no draw outside the design; chi-square p from 0.005 to 0.87 | `out/rng_fidelity.log` |
| Bribe bonus vs natural 10-spin Hex Hour (unweighted) | same distribution, KS p = 0.85 | `out/cross_mode.log` |
| Stake compliance checks | CRITICAL: PASS; mode RTP spread 0.000000 points | `out/compliance.log` |
| `studio release-check croakmancer --draft` | Technical checks: PASS; 5 manual blockers (legal, approvals) | `out/release_check.log` |
| `studio validate croakmancer`, pytest | VALID; 31 tests pass | run by the parent agent |

## Bug fixed (math 0.1 -> 0.2.1)

The SDK forces 4, 5 or 6 Hexbooks onto the entry reveal of every `force_freegame` distribution. The rules
also count Hexbooks that arrive with tumbles or after a Royal Sneeze Fireball, which is 47% of natural
triggers (`out/natural_base_probe.log`), so those triggers could never appear in the books. The base
`freegame` distribution now sets `natural_trigger`: its reveals are drawn unforced and the round repeats
until Hex Hour triggers (`game_executables.py` `draw_board`, test in `tests/test_math.py`). Base production
was re-run after the fix (`out/production_base_fix.log`):

```
[base] cost 1x  RTP 96.2000%  hit 1 in 3.46  max 10,000.00x  std 8.92  books 100,000
[bribe] cost 100x  RTP 96.2000%  hit 1 in 1.00  max 10,000.00x  std 1.28  books 100,000
[backfire] cost 300x  RTP 96.2000%  hit 1 in 1.00  max 10,000.00x  std 1.25  books 100,000
```

## Numbers (weighted, as served)

| | Base | Bribe the King (100x) | Royal Backfire (300x) |
| --- | --- | --- | --- |
| Hit rate / win above cost | 1 in 3.5 / 3.6% | 100% / 29.2% | 100% / 28.4% |
| Hex Hour | 1 in 300 spins, average 114.6x | average 96.2x | average 288.6x |
| Stage reach 1 / 2 / 3 | 1 in 1.6 / 6.1 / 33.5 | 1 in 1.8 / 6.6 / 27.4 | 1 in 1.0 / 1.3 / 2.5 |
| Max win odds | 1 in 5,000,002 | 1 in 50,000 | 1 in 33,333 |
| RTP split | base spins 58.6%, Hex Hour 37.6% | Hex Hour 96.0% | Hex Hour 96.1% |

Toads add 22.4 points of base RTP and the Royal Hoard 6.4; the Royal Sneeze adds about 5.4 points
(natural probe). Largest single book weight 0.029% (base); no zero-weight books; longest round 39 spins.

## Flags for the owner (not changed)

1. **Max win only on dedicated reels.** Every 10,000x book in base comes from the wincap distribution's
   own reels (`WCAP`); 0 natural base books reach the cap (`out/wincap_reachability.log`). This is how the
   SDK builds wincap books and is accepted practice, but the 1 in 5,000,002 base figure is the optimiser's
   weight on those books, not a natural rate.
2. **Resolved in math 0.2.2: buy prices raised to Bribe the King 120x and Royal Backfire 315x (owner
   decision).** After the re-run the served averages are 115.44x and 303.03x against natural means of 116.2x
   and 304.9x, and the share of buys returning less than cost matches the natural bonus (Bribe 73.8% served
   vs 74.6% natural; Backfire 70.7% vs 73.1%). Correction to the original note below: most of the
   below-cost share is inherent to the bonus (natural median about 74x), not caused by the optimiser. The
   optimiser still widens the spread of the served buy (served quantiles 10/25/50/75/90/99%: 19.2, 29.4,
   45.6, 132.7, 329.3, 732.2x vs natural 37.1, 50.2, 74.4, 120.9, 209.9, 759.9x, `out/cross_mode.log`).
   Original note: **Bought bonus is priced below the natural bonus.** A natural Hex Hour averages 114.6x; Bribe the King
   costs 100x and the optimiser serves it at 96.2x by shifting weight to low results: 70.8% of buys return
   less than their cost, and the served median is 39.9x vs 109.4x for a natural 10-spin bonus. It is RTP
   correct, but the buy plays visibly worse than the same bonus triggered naturally. Options: price Bribe
   the King near 115x to 120x, or accept it. Royal Backfire has the same pattern (71.5% below cost).
3. **Stage 3 is rarer than the target in base:** 1 in 33.5 served vs the 1 in 25 target (natural 1 in 23).
   The optimiser moved it; per-stage weighting would be needed to hold the target.
4. **Rule interpretation:** stage 3 promises at least 2 toads per Toad Storm, but if only one eligible
   cell exists, 1 toad lands (`out/rules_probe.log`). Transmute with no low on the board does nothing (11
   cases in 618,883 spells). Both are documented interpretations in `design/GDD.md`.
5. The backfire stage 3 toad count draw has chi-square p = 0.005 against the design weights with no
   outcome outside the design; consistent with the minimum-2 clamp above, worth a recheck if the clamp
   changes.

## math 0.3.0: natural bonus shape

Owner-approved proposal 1 of `design/EXCITEMENT_PASS.md`: serve the base Hex Hour and both bought bonuses in
the shape of the natural (unweighted) books. Only optimiser configuration in `game.yaml` changed; rules,
reels, pays, conditions (RTP split, 1 in 300 Hex Hour, wincap shares) and books did not.

### What changed

- `scaling`: one SDK scaling band per natural quantile slice of the bonus payout (base 23 bands, Bribe the
  King 22, Royal Backfire 24, all on the `freegame` criteria, probability 1). Each band multiplies the
  optimiser's trial weights in its payout range so that the served share of the band matches the natural
  share. Band factors were calibrated offline: the pinned optimiser binary
  (`.cache/optimizer-target/release/PigFarmRust.exe`) was run on a scratch copy of the 0.2.2 library (same
  books, lookup tables and force files) and each band was corrected by served/target over the ten ranked
  output distributions, 6 to 14 rounds per mode.
- Targets: natural band shares reweighted to the fence mean the conditions fix. Base: 0.38 RTP at 1 in 300
  is a 114x average round, 5.9% below the natural 121.2x, so the target is the natural shape with a capped
  exponential tilt (weight exp(-a min(x, 150)/100)), which spreads the reduction evenly (natural quantiles
  move 2% to 7%, stage means 2% to 5%). Buys: a power tilt to 115.2x and 302.7x (shape changes under 3%).
- `parameters`: the ranking that picks the published distribution among the trial combinations was the
  main source of the flattening. Base now ranks over 20 and 50 spins (0.2.2: 50/100/200), where a Hex Hour is
  rare and its shape barely moves the score; buys rank at `pmb_rtp` 0.962 (the RTP) over 50/100/200 buys
  (0.2.2: 1.0 over 10/20/50, which rewarded wide spreads); `num_show` 1,000 for base and Royal Backfire, 80
  for Bribe the King (the best of 1,000 kept picking the flattest bonus).
- Book hashes are unchanged from the 0.2.2 run (`out/run_manifest_0_3_0_run1.json`, full simulation):
  `books_base` bedc9ef0bb1d1fc2..., `books_bribe` 6315ad65a3b02e16..., `books_backfire` 20016a9a6fcd36ee...,
  `index.json` 7038718bf0fc9089...; reel CSVs and `reels.lock.json` identical.

### Production runs (three allowed, three used; `out/production_0_3_0.log`)

1. Full run (`studio math croakmancer --profile production`, 863.0 s: simulation 202.1 s, optimiser base
   34.9 s, Bribe 119.6 s, Backfire 215.0 s). Base and Royal Backfire met every target and are the
   published tables. Bribe the King did not: served quantiles 34.3 / 45.4 / 64.7 / 104.6 / 190.8 /
   1,029.9x, 99% +35.3% and stage 3 mean +35.1% (scratch harness, max-win books excluded).
2. Bribe only (`--modes bribe --skip-sims`) after correcting its bands by the ten run-1 distributions:
   quantiles -12.8 / -14.7 / -22.9 / +5.4 / +27.7 / -8.2% (same harness), fail.
3. Bribe only with the geometric mean of the run-1 and run-2 bands: published, fails the median only
   (table below).

The SDK optimiser is random: each run draws new trial distributions, and its trial generator adds fixed
extra bands at half, one and two times the fence mean (factors 150, 50 and 0.0001 in `main.rs`), so a run
either fills the low half or the tail, and the same configuration lands on different shapes. In scratch repeats of
near-final configurations, the share of ranked output distributions meeting every target was: base 21 of
40 (4 runs; the published one passed 1 of 4), Bribe the King 7 of 30 (published 0 of 3), Royal Backfire
5 of 10 (published passed). So a pass is likely for base and Royal Backfire, not guaranteed, and unlikely
for Bribe the King with the optimiser alone.

Production report (`artifacts/croakmancer/math/production/math-report.md` after run 3):

```
| Mode | Cost | Books | RTP | Hit rate | Win rate (> cost) | Avg win | Std | Max win | Max-win odds | Volatility |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 1x | 100,000 | 96.2000% | 1 in 3.46 | 3.66% | 3.33x | 13.93 | 10,000.00x | 1 in 5,000,002 | high |
| bribe | 120x | 100,000 | 96.2000% | 1 in 1.00 | 24.52% | 115.44x | 1.55 | 10,000.00x | 1 in 41,667 | low |
| backfire | 315x | 100,000 | 96.2000% | 1 in 1.00 | 26.25% | 303.03x | 1.38 | 10,000.00x | 1 in 31,746 | low |
```

### Acceptance (`natural_shape_check.py`, `out/natural_shape_0_3_0.log`)

Served = every bonus book at its lookup weight (max-win books included); natural = the `freegame` criteria
books unweighted. Base value = Hex Hour win as paid; buys = round payout.

```
Base Hex Hour (10,000 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 37.5x | 36.9x | -1.6% | +-15% | PASS |
| 25% quantile | 51.5x | 47.3x | -8.2% | +-15% | PASS |
| 50% quantile | 76.2x | 75.5x | -0.9% | +-15% | PASS |
| 75% quantile | 123.1x | 112.3x | -8.8% | +-15% | PASS |
| 90% quantile | 217.2x | 190.6x | -12.2% | +-15% | PASS |
| 99% quantile | 851.2x | 776.3x | -8.8% | +-25% | PASS |
| Mean, ends at stage 0 | 77.3x | 75.6x | -2.2% | +-15% | PASS |
| Mean, ends at stage 1 | 110.5x | 104.4x | -5.5% | +-15% | PASS |
| Mean, ends at stage 2 | 156.2x | 141.1x | -9.6% | +-15% | PASS |
| Mean, ends at stage 3 | 493.1x | 524.5x | +6.4% | +-15% | PASS |
| Under 20x | 0.45% | 0.33% | -0.12 points | +-1 point | PASS |
| Mean | 119.67x | 113.07x | -5.5% | info | |
| 500x or more | 1 in 43 | 1 in 57 | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.65 / 1 in 6.02 / 1 in 23.04 | 1 in 1.68 / 1 in 6.45 / 1 in 26.27 | | info | |
mode: rtp 0.962000  max_win_1_in 5,000,001.81  hit_1_in 3.46  hex_hour_1_in 299.98  rtp_base_spins 0.580000  rtp_hex_hour_books 0.382000  spins_no_bonus_share 0.996666  no_bonus_win_gt_1x 0.033360  no_bonus_win_gt_5x 0.026235  no_bonus_win_gt_10x 0.017076  no_bonus_win_gt_20x 0.005191  no_bonus_win_median_of_wins_x 0.800000
result: PASS {'quantiles': True, 'stage_means': True, 'under_20x': True}

Bribe the King (99,900 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 37.4x | 32.9x | -12.0% | +-15% | PASS |
| 25% quantile | 50.5x | 43.3x | -14.3% | +-15% | PASS |
| 50% quantile | 74.7x | 60.9x | -18.5% | +-15% | FAIL |
| 75% quantile | 121.2x | 117.0x | -3.5% | +-15% | PASS |
| 90% quantile | 210.1x | 233.6x | +11.2% | +-15% | PASS |
| 99% quantile | 761.0x | 852.0x | +12.0% | +-25% | PASS |
| Mean, ends at stage 0 | 76.7x | 70.2x | -8.5% | +-15% | PASS |
| Mean, ends at stage 1 | 109.4x | 108.1x | -1.2% | +-15% | PASS |
| Mean, ends at stage 2 | 155.7x | 164.6x | +5.7% | +-15% | PASS |
| Mean, ends at stage 3 | 476.2x | 510.7x | +7.2% | +-15% | PASS |
| Under 20x | 0.45% | 0.87% | +0.42 points | +-1 point | PASS |
| Mean | 116.23x | 115.44x | -0.7% | info | |
| 500x or more | 1 in 46 | 1 in 37 | | info | |
| Under cost | 74.6% | 75.5% | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.67 / 1 in 6.33 / 1 in 25.23 | 1 in 1.72 / 1 in 6.41 / 1 in 24.12 | | info | |
mode: rtp 0.962000  max_win_1_in 41,666.67
result: FAIL {'quantiles': False, 'stage_means': True, 'under_20x': True}

Royal Backfire (99,800 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 54.3x | 49.4x | -9.0% | +-15% | PASS |
| 25% quantile | 85.4x | 79.1x | -7.4% | +-15% | PASS |
| 50% quantile | 155.5x | 159.4x | +2.5% | +-15% | PASS |
| 75% quantile | 339.0x | 337.1x | -0.6% | +-15% | PASS |
| 90% quantile | 711.5x | 711.0x | -0.1% | +-15% | PASS |
| 99% quantile | 2,118.2x | 2,078.2x | -1.9% | +-25% | PASS |
| Mean, ends at stage 1 | 107.5x | 104.2x | -3.1% | +-15% | PASS |
| Mean, ends at stage 2 | 187.1x | 184.7x | -1.3% | +-15% | PASS |
| Mean, ends at stage 3 | 487.0x | 492.3x | +1.1% | +-15% | PASS |
| Under 20x | 0.20% | 0.45% | +0.25 points | +-1 point | PASS |
| Mean | 304.92x | 303.03x | -0.6% | info | |
| 500x or more | 1 in 6 | 1 in 6 | | info | |
| Under cost | 73.1% | 73.7% | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.00 / 1 in 1.21 / 1 in 2.28 | 1 in 1.00 / 1 in 1.22 / 1 in 2.32 | | info | |
mode: rtp 0.962000  max_win_1_in 31,746.03
result: PASS {'quantiles': True, 'stage_means': True, 'under_20x': True}

all modes: FAIL
```

Before (math 0.2.2 tables, same script with `--lut-dir`, `out/natural_shape_0_2_2.log`): base served
quantiles 59.1 / 80.6 / 107.4 / 132.0 / 172.7 / 247.9x, 500x or more 1 in 1,397, stage 3 mean 149.5x;
Bribe the King 19.5 / 29.7 / 45.9 / 133.0 / 329.5 / 732.7x with 10.87% under 20x; Royal Backfire 34.6 /
60.6 / 125.5 / 408.9 / 864.4 / 1,750.6x with 2.65% under 20x and stage 1 mean -24.2%. Every mode failed.

### Mode-level checks

| Check | 0.2.2 | 0.3.0 | Evidence |
| --- | --- | --- | --- |
| RTP base / Bribe / Backfire | 96.2000% each | 96.2000% each | math-report.md |
| Hex Hour frequency (base) | 1 in 299.98 | 1 in 299.98 | `natural_shape_*.log` |
| Base spins RTP / Hex Hour books RTP | 0.580000 / 0.382000 | 0.580000 / 0.382000 | same |
| Base hit rate | 1 in 3.46 | 1 in 3.46 | same |
| Max-win odds base / Bribe / Backfire | 1 in 5,000,002 / 41,667 / 31,746 | unchanged | math-report.md |
| Base std | 8.85 | 13.93 | math-report.md |

The base-game spins (no Hex Hour) are re-weighted in every run: spins paying above 1x 3.83% -> 3.34%,
above 10x 1.73% -> 1.71%, above 20x 0.44% -> 0.52%, median winning spin 0.6x -> 0.8x, at the same RTP
(0.58) and hit rate. Buy max-win odds stay inside the owner's 1 in 30,000 to 1 in 500,000.

### Independent audit re-run on the 0.3.0 tables

| Check | Result | Evidence |
| --- | --- | --- |
| Independent replay of every production book | 300,000 books, 0 failures | `out/replay_0_3_0.log` |
| RTP from lookup tables | 96.200000% in every mode | `out/analysis_0_3_0.log`, compliance |
| Base Hex Hour vs Bribe the King, natural books | KS p = 0.8547 (books unchanged) | `out/cross_mode_0_3_0.log` |
| Stake compliance checks | CRITICAL: PASS, 85 PASS lines, 0 FAIL | `out/compliance_0_3_0.log` |
| `studio validate croakmancer` (development and production profiles), `studio test croakmancer` | VALID; pytest 31 passed, vitest 32 passed, svelte-check 0 errors | run in this pass |

### Gap and options for the owner

Bribe the King misses one target: the served median is 60.9x against 74.7x natural (-18.5%, target
+-15%); everything else passes, including under 20x (0.87% vs 10.87% before). Base Hex Hour and Royal
Backfire pass. Because the optimiser output is random, a future re-run of the same configuration can
move any mode in or out of tolerance; the acceptance script must be re-run after every production run.

The documented alternative meets every target deterministically: set each buy's (and the base Hex Hour's)
`freegame` weights proportional to the natural books with the tilt above and let only the wincap share be
solved. A scratch computation on these books gives quantile deviations of -0.3% to -2.0% and stage means
-0.4% to -1.1% for Bribe the King, under 1% for Royal Backfire, and -2.4% to -7.1% (quantiles) and -2.3% to
-5.4% (stage means) for the base Hex Hour. The factory has no custom lookup weighting today (the
publish tables come only from the Rust optimiser, `studio_math/optimizer.py`), so this needs a game-agnostic
factory feature in `packages/shared-math` (not `upstream/`) and an owner decision; it was not built here.

## math 0.3.1: deterministic natural bonus shape

The three production modes now use `optimization.strategy: natural`. No new simulation, reel change,
price change or reroll was needed. The production manifest records `modes_simulated: []`. The hashes of
all three compressed book files, `index.json`, and all reel inputs match `out/run_manifest_0_3_0_final.json`.
Compare `out/run_manifest_0_3_1.json` for the per-criterion integer mass and payout moment.

A row in the SDK's segmented lookup defines its natural criterion, except that all books at 10,000x belong
to the cap budget, regardless of origin. This includes one incidental cap in Bribe and four in Backfire.
The forced cap budget is not estimated from the number of simulated cap books. In base, freegame alone
has mass 1/300; cap is a separate triggering group, explaining the combined `hex_hour_1_in 299.98`.
The base freegame payout budget includes the triggering spin; the shape check below subtracts that spin.

Base freegame uses a single capped tilt (150x), both bought freegames use a single log(1 + payout) tilt,
and ordinary basegame uses the linear minimum-KL tilt. Expanding the fit into integer weights preserves
each criterion's RTP contribution and probability exactly. This is not a claim that the served shape is
identical to natural: the configured base freegame mean is below the raw mean. The 75th, 90th and 99th
base quantiles exceed the aspirational +-5%, but every formal acceptance target passes. Both buys are
within +-5% at all six quantiles. The change also affects ordinary base wins: compare the above-cost rate
in the old and new production tables, not just feature medians. No RTP or hit-frequency budget changed.

### Production table (verbatim)

```
| Mode | Cost | Books | RTP | Hit rate | Win rate (> cost) | Avg win | Std | Max win | Max-win odds | Volatility |
|---|---|---|---|---|---|---|---|---|---|---|
| base | 1x | 100,000 | 96.2000% | 1 in 3.46 | 14.36% | 3.33x | 12.78 | 10,000.00x | 1 in 5,000,000 | high |
| bribe | 120x | 100,000 | 96.2000% | 1 in 1.00 | 25.14% | 115.44x | 1.48 | 10,000.00x | 1 in 41,667 | low |
| backfire | 315x | 100,000 | 96.2000% | 1 in 1.00 | 26.70% | 303.03x | 1.38 | 10,000.00x | 1 in 31,746 | low |
```

### Independent acceptance (verbatim)

```
Served vs natural bonus shape; lookup tables: C:\Users\Garza\stake-slot-studio\games\croakmancer\math\croakmancer\library\publish_files

Base Hex Hour (10,000 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 37.5x | 36.6x | -2.4% | +-15% | PASS |
| 25% quantile | 51.5x | 49.7x | -3.5% | +-15% | PASS |
| 50% quantile | 76.2x | 72.6x | -4.7% | +-15% | PASS |
| 75% quantile | 123.1x | 114.7x | -6.8% | +-15% | PASS |
| 90% quantile | 217.2x | 201.7x | -7.1% | +-15% | PASS |
| 99% quantile | 851.2x | 796.5x | -6.4% | +-25% | PASS |
| Mean, ends at stage 0 | 77.3x | 75.7x | -2.1% | +-15% | PASS |
| Mean, ends at stage 1 | 110.5x | 105.0x | -5.0% | +-15% | PASS |
| Mean, ends at stage 2 | 156.2x | 147.7x | -5.4% | +-15% | PASS |
| Mean, ends at stage 3 | 493.1x | 481.7x | -2.3% | +-15% | PASS |
| Under 20x | 0.45% | 0.51% | +0.06 points | +-1 point | PASS |
| Mean | 119.67x | 113.07x | -5.5% | info | |
| 500x or more | 1 in 43 | 1 in 49 | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.65 / 1 in 6.02 / 1 in 23.04 | 1 in 1.68 / 1 in 6.32 / 1 in 25.41 | | info | |
mode: rtp 0.962000  max_win_1_in 5,000,000.00  hit_1_in 3.46  hex_hour_1_in 299.98  rtp_base_spins 0.580000  rtp_hex_hour_books 0.382000  spins_no_bonus_share 0.996666  no_bonus_win_gt_1x 0.140729  no_bonus_win_gt_5x 0.019964  no_bonus_win_gt_10x 0.006452  no_bonus_win_gt_20x 0.001521  no_bonus_win_median_of_wins_x 1.000000
result: PASS {'quantiles': True, 'stage_means': True, 'under_20x': True}

Bribe the King (99,900 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 37.4x | 37.3x | -0.3% | +-15% | PASS |
| 25% quantile | 50.5x | 50.4x | -0.2% | +-15% | PASS |
| 50% quantile | 74.7x | 74.4x | -0.4% | +-15% | PASS |
| 75% quantile | 121.2x | 120.5x | -0.6% | +-15% | PASS |
| 90% quantile | 210.1x | 208.4x | -0.8% | +-15% | PASS |
| 99% quantile | 761.0x | 748.7x | -1.6% | +-25% | PASS |
| Mean, ends at stage 0 | 76.7x | 77.0x | +0.4% | +-15% | PASS |
| Mean, ends at stage 1 | 109.4x | 108.8x | -0.5% | +-15% | PASS |
| Mean, ends at stage 2 | 155.7x | 154.5x | -0.7% | +-15% | PASS |
| Mean, ends at stage 3 | 476.2x | 469.0x | -1.5% | +-15% | PASS |
| Under 20x | 0.45% | 0.46% | +0.01 points | +-1 point | PASS |
| Mean | 116.23x | 115.44x | -0.7% | info | |
| 500x or more | 1 in 46 | 1 in 47 | | info | |
| Under cost | 74.6% | 74.8% | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.67 / 1 in 6.33 / 1 in 25.23 | 1 in 1.68 / 1 in 6.36 / 1 in 25.56 | | info | |
mode: rtp 0.962000  max_win_1_in 41,666.67
result: PASS {'quantiles': True, 'stage_means': True, 'under_20x': True}

Royal Backfire (99,800 natural books)
| Metric | Natural | Served | Deviation | Target | Result |
| --- | --- | --- | --- | --- | --- |
| 10% quantile | 54.3x | 54.1x | -0.4% | +-15% | PASS |
| 25% quantile | 85.4x | 85.1x | -0.4% | +-15% | PASS |
| 50% quantile | 155.5x | 154.7x | -0.5% | +-15% | PASS |
| 75% quantile | 339.0x | 336.6x | -0.7% | +-15% | PASS |
| 90% quantile | 711.5x | 707.3x | -0.6% | +-15% | PASS |
| 99% quantile | 2,118.2x | 2,109.7x | -0.4% | +-25% | PASS |
| Mean, ends at stage 1 | 107.5x | 109.0x | +1.4% | +-15% | PASS |
| Mean, ends at stage 2 | 187.1x | 186.4x | -0.4% | +-15% | PASS |
| Mean, ends at stage 3 | 487.0x | 483.8x | -0.7% | +-15% | PASS |
| Under 20x | 0.20% | 0.20% | +0.00 points | +-1 point | PASS |
| Mean | 304.92x | 303.03x | -0.6% | info | |
| 500x or more | 1 in 6 | 1 in 6 | | info | |
| Under cost | 73.1% | 73.3% | | info | |
| Stage reach 1 / 2 / 3 | 1 in 1.00 / 1 in 1.21 / 1 in 2.28 | 1 in 1.00 / 1 in 1.21 / 1 in 2.29 | | info | |
mode: rtp 0.962000  max_win_1_in 31,746.03
result: PASS {'quantiles': True, 'stage_means': True, 'under_20x': True}

all modes: PASS
```

### Replay, compliance and repeatability

`replay_books.py` ran against the final production tables before `natural_shape_check.py`, `analyse.py`
and `compliance_check.py`. The analysis reports `rtp_exact: 96.200000%` in each mode. Compliance reports
`CRITICAL: PASS`. The independent replay and the fresh, separate-directory deterministic fits returned:

```
[base] books checked 100,000  passed 100,000  failures 0  lookup rows 100,000  (7.9 s)
[bribe] books checked 100,000  passed 100,000  failures 0  lookup rows 100,000  (52.7 s)
[backfire] books checked 100,000  passed 100,000  failures 0  lookup rows 100,000  (58.1 s)

base: exact RTP 481/500, 100,000 positive weights, repeat SHA-256 c0cc1686221f9b49f6bc97f3fefc371799c9322293b1a6db5f94bfde07ddc987 MATCH
  wincap: weight 225179976, share 1/5000000, payout moment 225179976000000, books 100
  0: weight 800460975220024, share 74649979/105000000, payout moment 0, books 40000
  freegame: weight 3752999600000, share 1/300, payout moment 42784195440000000, books 10000
  basegame: weight 321685680000000, share 2/7, payout moment 65302193040000000, books 49900
bribe: exact RTP 481/500, 100,000 positive weights, repeat SHA-256 b9be0d56193a35ab691afa0038281f40b104d6211e6c7c4afcade22de8c60043 MATCH
  wincap: weight 27021597762, share 3/125000, payout moment 27021597762000000, books 101
  freegame: weight 1125872885152238, share 124997/125000, payout moment 12970366925760000000, books 99899
backfire: exact RTP 481/500, 100,000 positive weights, repeat SHA-256 b3f0f57f366f146ff5dc964d22f3a5f54cdbd953e32c15722c907e3da0682bfb MATCH
  wincap: weight 35465847039, share 63/2000000, payout moment 35465847039000000, books 204
  freegame: weight 1125864440152961, share 1999937/2000000, payout moment 34082679004479000000, books 99796
```

Evidence: `out/production_0_3_1.log`, `out/natural_shape_0_3_1.log`, `out/analysis_0_3_1.log`,
`out/compliance_0_3_1.log`, `out/replay_0_3_1.log`, `out/reproduce_0_3_1.log`. Development only,
`LEGAL_REVIEW_PENDING`; no request to submit or publish.
