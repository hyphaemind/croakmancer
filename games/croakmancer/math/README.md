# Math

`croakmancer/` is an SDK-shaped game folder (the Math SDK expects `games/<game_id>/`). The studio binds the
SDK's `PATH_TO_GAMES` to this `math/` folder, so the SDK reads `croakmancer/reels/*.csv` and writes
`croakmancer/library/` here, without copying or modifying the SDK.

- `game.yaml` (two levels up) defines symbols, paytable, board, mechanics (Royal Sneeze, Hex Wheel,
  Backfire Candles), reel recipes, bet modes, distributions, optimisation targets and simulation profiles.
- `croakmancer/game_executables.py` implements the title mechanics (rules in its docstring and in
  `design/GDD.md`); `game_events.py` emits the custom events (`events/*.schema.json`).
- `reels/*.csv` are generated once (`studio math croakmancer --generate-reels`) and committed:
  BR0 (base 6x5), FR5/FR6/FR7 (Hex Hour 6x5/6x6/6x7, base game bonus and Bribe the King), FB5/FB6/FB7
  (Royal Backfire 6x5/6x6/6x7), WCAP (max-win search). Regenerating changes the math and requires `--force`
  and a math version bump. Each set is generated from its own recipe and a seed derived from
  `reel_seed` and the set name, so adding a set leaves the other files byte-identical.
- `library/` is build output (git-ignored): books, lookup tables, force files and `publish_files/`.
- `mechanics_report.py`: stage reach rates, spells, toads, Royal Hoard from the publish files.
- `audit/`: independent math audit (`audit/AUDIT.md`): a replay checker that does not import the game code
  (`replay_books.py`, with a mutation self-test), a natural base-game probe, RTP/optimiser analysis,
  Stake Engine compliance checks. Re-run `audit/replay_books.py` after every production run.
- The base `freegame` criteria draws unforced reveals (`extra.natural_trigger`) so Hex Hours completed by
  tumble or Fireball Hexbooks appear in the books; each such book needs about 180 base draws (the SDK prints
  "High repeat count" warnings for the few that need over 1,000; they are harmless).
- `stage_fixtures.py`: adds rounds ending at stages 2 and 3 where reachable, plus a `rules040` round
  per mode showing Double Hex, a guaranteed Toad Storm, the Royal Hoard cash-out and, in Toadpocalypse
  Now, the Crown Toad. After regenerating fixtures, run `scripts/studio frontend croakmancer test`
  to check every configured mode and the current event contract.

Commands:

    scripts/studio math croakmancer --profile development
    .venv/Scripts/python games/croakmancer/math/mechanics_report.py --profile development
    scripts/studio fixtures croakmancer && .venv/Scripts/python games/croakmancer/math/stage_fixtures.py
    scripts/studio math croakmancer --profile production      # sims + deterministic weighting
    scripts/studio math croakmancer --profile production --skip-sims   # same books, weights and validation

Math 0.4.0 has six modes: base (1x), ante "Royal Petition" (1.25x, Hex Hour 1 in 184), bribe "Bribe the King"
(120x), backfire "Royal Backfire" (405x), decree "Royal Decree" (645x) and toadpocalypse "Toadpocalypse Now"
(835x). New Hex Hour rules (game.yaml `mechanics.hex_hour_rules`, `hex_wheel.double_hex`): guaranteed Toad
Storm after a stage-up, Royal Hoard cash-out, Crown Toad (Toadpocalypse Now) and the Double Hex segment. The
Hex Wheel is Fireball / Transmute / Toad Storm / Dud at 50 each of 200, with fewer toads per storm and smaller
plates, so a natural Hex Hour is worth what it was in 0.3.1. Every buy is priced as its natural mean / its
freegame RTP share, rounded to 5x (probes: `design/excitement_pass/ladder_probe.py`); max-win odds per buy are
set by the wincap rtp (1 in 35,273 to 1 in 41,667). The production run of all six modes took 18m31s on 12
cores (`audit/out/production_0_4_0.log`); compressed books: base and ante 58 MB each, bribe 400 MB, backfire
458 MB, decree 573 MB, toadpocalypse 439 MB. Production table and audit: `audit/AUDIT.md`, section math 0.4.0;
the buy ladder as served: `audit/buy_ladder.py`.

Math 0.3.1 uses `optimization.strategy: natural` for all three modes. The base Hex Hour uses a 150x capped
payout tilt; the bought features use log(1 + payout). The basegame uses the default minimum-KL linear
tilt. Each book keeps a positive integer weight. The mode RTP, criterion shares and payout contributions
hold exactly in the integers, including every incidental cap hit. With the same input CSVs and config,
there is no reason to re-roll: the published tables are byte-identical. For the production table, exact
hashes and natural-shape acceptance, see `audit/AUDIT.md`, section `math 0.3.1`.

To recheck a build, run `audit/replay_books.py` first (its per-book CSVs contain the lookup weights), then
`audit/natural_shape_check.py`, `audit/analyse.py` and `audit/compliance_check.py` with the project Python.

Historical production benchmark (measured 2026-11-25 on 12 cores / 34 GB, math 0.2.0): 100,000 books per mode with 10 threads.
run-manifest timings: simulation 170.1 s, optimiser base 46.3 s / bribe 82.3 s / backfire 116.3 s, total
702.9 s. Publish files are large because every bonus book carries 10-25 boards of up to 6x9 padded symbols:
books_base 58 MB, books_bribe 392 MB, books_backfire 452 MB compressed (limit 4 GiB per file).
`--skip-sims` re-runs only weighting and validation. In that historical SDK optimiser run, repeating the
fit gave similar statistics but different weights; this does not apply to the current natural strategy.

Pricing check before production: compare each bought mode's natural (unweighted, non-wincap) average with
cost x RTP, from `mechanics_report.py` on development files. Royal Backfire has its own strips (FB5/FB6/FB7)
because the shared Hex Hour strips gave it about 230x against 288.6x; with FB strips it is 304.53x natural
in production. Max-win odds per buy are `wincap.rtp x cost / 10,000` (the optimiser's 10,000x fence), so
they are set in the optimisation conditions, not by the reels.
