# Custom book events

One `<type>.schema.json` (JSON Schema draft 2020-12) per custom event emitted by this title's math
(`math/croakmancer/game_events.py`). Registered in game.yaml under `events.custom`. `studio validate` checks
that each has a frontend type/guard/handler; `studio test` validates every sampled book against these
schemas and replays it against an independent model (`tests/test_math.py`).

Positions use SDK padded rows (row 1 = first visible row), like `winInfo` and `tumbleBoard`; the board is
6x5, 6x6 (Backfire stage 2) or 6x7 (stage 3), so rows go up to 7 and reels 0-5.

| Event | When |
|---|---|
| `hexHourStart` | right after `freeSpinTrigger`: starting stage, candles, Royal Hoard, rows, spins |
| `spellCast` | right after a reveal: Royal Sneeze (base) or the Hex Wheel spell (every Hex Hour spin); Fireball is followed by a `tumbleBoard` of the burned cells. `guaranteed: true`: the Toad Storm after a stage-up (or the Toadpocalypse Now opening), no wheel draw. Double Hex: two `spellCast` events with `combo: true`, `comboIndex` 0 then 1, order Fireball, Transmute, Toad Storm (math 0.4.0) |
| `toadDrop` | after a Toad Storm `spellCast`: toad cells, plates, replaced symbols |
| `toadMultiply` | winning Hex Hour spin with toads, after the last tumble: plates + Royal Hoard = multiplier, baseWin x multiplier = win; followed by `setWin` |
| `toadToPond` | dead Hex Hour spin with toads: plates added to the Royal Hoard |
| `meterCharge` | dead Hex Hour spin, after `setTotalWin`: candles lit (max 9) |
| `stageUp` | at 3/6/9 candles: stage, +3 spins, new rows, Royal Hoard (doubled at stage 2), minimum toads |
| `crownToad` | Toadpocalypse Now only (math 0.4.0): `crowned` right after the first stage-3 `toadDrop` (its highest plate); `held` right after every later `reveal` (the Crown Toad covers the drawn symbol) |
| `hoardPayout` | end of Hex Hour, before `freeSpinEnd` (math 0.4.0): the Royal Hoard pays hoard x base bet, truncated at the win cap; followed by `setTotalWin` |

Full spin order: `design/GDD.md` (Book events).
