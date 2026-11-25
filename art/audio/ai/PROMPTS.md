# AI audio provenance log

Provider: ElevenLabs Text to Sound Effects, API `/v1/sound-generation`, plan Starter (paid, commercial use for sound effects).
Every generated file is logged here with prompt and settings. No artist, franchise or third-party work is named in prompts.
Legal note: SFX output may only ship combined with other material (ElevenCreative Terms, Exhibit 4). Web builds expose asset files; this stays under LEGAL_REVIEW_PENDING.

## sfx_books_collide_impact

| take | file | settings | result |
| --- | --- | --- | --- |
| 1 | `raw/sfx_books_collide_impact_take1.pcm` | duration 3, prompt influence 0.6, output `pcm_48000` | Rejected. Decoded as 16-bit stereo 48 kHz: 99.6 % of energy at about 24 Hz, 4397 clipped samples. Not usable on phones. |
| 2 | `raw/sfx_books_collide_impact_take2.mp3` | duration 3, prompt influence 0.6, output `mp3_44100_128` (default) | Review candidate. Pre-hit rattle 0 to 350 ms, main slam at 354 ms, shimmer partials 5 to 15 kHz, decays by about 1.8 s, peak -0.02 dBFS, no clipping. |

Take 1 prompt: "Two heavy enchanted leather-bound spellbooks slam together in mid-air: sharp crack of leather and wooden boards, deep sub-bass boom, magical choir-like shimmer burst, glittering sparkles and paper debris settling, epic fantasy game impact, close and punchy, no music, no voice"

Take 2 prompt: "Two heavy leather-bound spellbooks slam together in mid-air: sharp leather and wood crack at the start, punchy low thud, bright magical shimmer burst with glittering chimes, fluttering paper debris settling, epic fantasy game impact, close and crisp, no music, no voice"

Edit for the cue (`wav/sfx_books_collide_impact_ai2_hit.wav`): resampled to 48 kHz, cut 4 ms before the main slam onset (354.4 ms) so the transient sits on the impact frame, 2 ms fade in, trimmed below -60 dBFS with a 20 ms fade out, peak normalized to -3 dBFS. Length 2.322 s.

## Full foley pass (user picked ElevenLabs over the procedural version)

- Specs, prompts and fit settings per sound: `specs.py` (one take per shipped variant; `sfx_count_tick` variants are cut from one take of separate ticks).
- Every request with prompt, duration, prompt influence, loop flag and sha256 of the take: `jobs.json`.
- Fitting, layering and level matching: `build_ai.py`; per-file fit results: `fits.json`. Rebuild everything with `python build_ai.py`.
- Prompts describe what is on screen at the cue frame: gold-trimmed stone reel cells, glass potion and gem symbols, the purple leather Hexbook with teeth, gold coins, the green proclamation plaque with gold trumpets, the night swamp.
- Tonal parts stay procedural in the game key (D minor): Hexbook land stingers, trigger impact, miss deflate and win impact layer the AI take over the procedural version; stings, music, riser and the neutral tone stay procedural.
- `sfx_books_fly_whoosh`: take 1 peaked at 0.34 s and left a silent gap over the fly frames; take 3 rises for 0.6 s and stops at its loudest point, matching fly (frame 30) to collide (66).
- Superseded procedural versions are archived in `../_synth/wav/`.
