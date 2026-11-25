# Croakmancer names

Canonical player-facing names (rename pass, user instruction). Asset IDs (H1, S, T, W1, M1, P1, B1, B2, G1...) are unchanged.

| Old | New |
| --- | --- |
| Toadally Miscast | Croakmancer |
| Archmage Croaksworth | King Croakus the Unblinking (short: Croakus) |
| Spell wheel / astrolabe | Hex Wheel |
| Polymorph / Toad Rain / Fizzle | Transmute / Toad Storm / Dud |
| Miscast Meter | Backfire Candles |
| Stage 1 Catastrophic Miscast | Backfire (Toadquake and Toadpocalypse unchanged) |
| Pond | Royal Hoard |
| Toad (multiplier symbol T) | Hex Toad |
| Spellbook (scatter S) | Hexbook |
| Free spins / Spell-Off | Hex Hour |
| Archmage Sneeze | Royal Sneeze |
| Bribe the Toad / Super Miscast | Bribe the King / Royal Backfire |
| Big win tiers: Mildly Magical, Concerning, Alert the Council, TOADALLY | Big Hex, Mega Hex, Epic Hex, CROAKMANCER |
| Max win banner: You Are Now Legally a Toad | All Hail the Croakmancer |

Banners, buy cards and menus stay text-free in the art; the engine renders these names. The wordmark (`art/branding/wordmark/`) is the only drawn lettering.

## Renamed in this pass

Files and folders (`git mv`, history kept):
- `docs/ART_BRIEF_toadally_miscast.md` -> `docs/ART_BRIEF_croakmancer.md`
- `art/spine/H1_croaksworth/` -> `art/spine/H1_croakus/` (and `H1_croaksworth_source_1024.png` -> `H1_croakus_source_1024.png` inside it)
- `art/symbols/H1_croaksworth.psd`, `_1x.png`, `_2x.png`, `_glow_2x.png` -> `art/symbols/H1_croakus*`

Text, notes and mockup copy (by `art/branding/rename_pass.py`, then checked by grep and on the rerendered screens):
- `README.md`, `docs/ART_BRIEF_croakmancer.md` (all sections, including the screen-layout diagram and future file names `B1_bribe_the_king_2x.png`, `B2_royal_backfire_2x.png`)
- `art/prompts.md` (prose and headings), `art/qa_report.md`, `art/_anchor/approved_direction.md`, `art/spine/H1_croakus/RIG_PLAN.md`, `art/_src/h1_pipeline.py` (output paths and comments)
- Board mockup: `art/citadel/board.html`, `board.js`, `board.css`, `board-architecture.js`, `BOARD.md` (title, Hex Wheel, Royal Hoard / banked Hex Toads, Backfire Candles, King Croakus labels, proclamation copy); rerendered `base_A.png`, `base_B.png`, `bonus_fit.png`, `proclamation.png`
- Menus: `art/citadel/menus.html`, `menus.js`, `menus-render.mjs`, `menus-illumination.svg` (Bribe the King, Royal Backfire, Hex Hour spins, Royal Hoard; settings storage key `croakmancer-citadel-preferences-v1`); rerendered `buy.png`, `settings.png`
- Casting sheet: `art/citadel/finish_h1.py` label; rerendered `H1_review.jpg`
- Agent notes: the `slot-art-production` skill (game name and a rename procedure)

Deliberately not renamed:
- Verbatim generator prompts (fenced blocks in `art/prompts.md`, `art/_raw/**/*.json`): records of what was actually submitted.
- `art/_archive/` (rejected v1, v2 and horror tests): dated history.
- The GitHub repo slug `hyphaemind/toadally-miscast` and local folder name: renaming the repo is a separate decision.
- `docs/diagrams/*.png`: the user's source diagrams with old labels baked in.
- Engine event names in the brief (`spellCast`, `toadDrop`, `toadToPond`, `meterCharge`): code identifiers, not player-facing.
- Lowercase scenery words (the swamp pond with lily pads, background toad rain during Toadpocalypse) and the joke "a possible Archmage candidate".
- `art/spine/citadel-motion/` (animation overhaul in progress): its scene names are renamed when that pass is committed.

## Logo decision

The user chose direction C, Carved Banner, as designed: the original crest with the frog unchanged, hung above the CROAKMANCER banner instead of breaking into its top edge. Master: `art/branding/wordmark/CROAKMANCER_C_carved_banner_stacked.png`, with `_dark`, `_light` and `_tile300` previews; source `build_wordmarks.mjs` (`optionCStacked`). The G1 emblem (`art/branding/G1_emblem*`) stays a separate brief asset and is not part of the logo. An attempt that merged the wordmark with G1 was rejected and archived in `art/_v2_rejected/branding/logo_merged_with_G1/`. A and B remain as alternates.
