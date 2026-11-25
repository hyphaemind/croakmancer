# Croakmancer Audio -- Synthesis Recipes & Provenance

Every sound in this library is produced by original, deterministic Python/numpy code
(`kit.py` + `build_library.py`) driven by a seeded RNG. Exception: the foley files marked `source: elevenlabs` in manifest.json use ElevenLabs Text to
Sound Effects takes (paid Starter plan, commercial use); prompts and fits are in `ai/specs.py`,
`ai/jobs.json` and `ai/PROMPTS.md`, and the procedural versions they replace are archived in
`_synth/wav/`. No third-party sample library or recorded material was used. Every waveform is built from oscillators, noise and filters synthesized
from scratch, so the studio owns all rights outright.

Running `python build_library.py` from `art/audio/src/` regenerates every file
byte-for-byte identically (fixed seeds -> identical floating point samples -> identical PCM).
Filters are RBJ-cookbook one-pole/biquad designs evaluated in the frequency domain (see the
`kit.py` module docstring); reverb is a synthetic exponential-noise impulse response, convolved
(stereo, decorrelated L/R IRs); loops are generated slightly long and the tail is folded back
onto the head with an equal-power crossfade (`kit.seamless_fold`) so reverb/arrangement energy
wraps musically instead of clicking.

## Per-file recipes

### amb_swamp_frogs
- Seed: `282300451`
- Recipe: 16s seamless swamp ambience: bandpassed water-noise bed, 5 cricket voices (gated tones at distinct chirp rates), ~26 scattered frog croaks/ribbits at randomized pitch/formant, folded at the loop point via crossfade so the seam is inaudible

### croak_chorus
- Seed: `12804333`
- Recipe: nine overlapping comic frog croaks/ribbits at scattered pitches and times, ~1.5s

### croak_comic_v1
- Seed: `1436843036`
- Recipe: surprised comic croak: pulse-train vocal sac (150Hz) through a 550Hz formant, fast tremolo

### croak_comic_v2
- Seed: `1415976491`
- Recipe: surprised comic croak: pulse-train vocal sac (162Hz) through a 550Hz formant, fast tremolo

### croak_comic_v3
- Seed: `1444980850`
- Recipe: surprised comic croak: pulse-train vocal sac (174Hz) through a 550Hz formant, fast tremolo

### croak_comic_v4
- Seed: `1474478661`
- Recipe: surprised comic croak: pulse-train vocal sac (186Hz) through a 550Hz formant, fast tremolo

### croak_comic_v5
- Seed: `1387123904`
- Recipe: surprised comic croak: pulse-train vocal sac (198Hz) through a 550Hz formant, fast tremolo

### croak_royal
- Seed: `328042319`
- Recipe: one dignified low croak (72Hz vocal sac, slow tremolo, low 380Hz formant), ~0.6s

### mus_base_loop
- Seed: `388405747`
- Recipe: 96 BPM 4/4, 24 bars (6 bars each: i-VI-VII-i), D Dorian. Layers: hurdy-gurdy drone (D2, bowed saw + buzz), string pad per chord section, Karplus-Strong lute 8th-note arpeggios outlining each chord, light war drum on beats 1 & 3, an 8-bar brass phrase. Reverb tail folded back to the start via crossfade so the loop is seamless.

### mus_bigwin_l0
- Seed: `68810131`
- Recipe: 124.138 BPM (beat=29 frames@60fps), 2/4, 8 bars (7.7333s), big-win fanfare stem l0 (progression i-i-VI-VII-i-VI-VII-i, D Dorian). Layer: string pad + timpani pulse on every bar. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bigwin_l1
- Seed: `68810131`
- Recipe: 124.138 BPM (beat=29 frames@60fps), 2/4, 8 bars (7.7333s), big-win fanfare stem l1 (progression i-i-VI-VII-i-VI-VII-i, D Dorian). Layer: adds brass chord stabs every bar. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bigwin_l2
- Seed: `68810131`
- Recipe: 124.138 BPM (beat=29 frames@60fps), 2/4, 8 bars (7.7333s), big-win fanfare stem l2 (progression i-i-VI-VII-i-VI-VII-i, D Dorian). Layer: adds sustained choir chords every 2 bars. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bigwin_l3
- Seed: `68810131`
- Recipe: 124.138 BPM (beat=29 frames@60fps), 2/4, 8 bars (7.7333s), big-win fanfare stem l3 (progression i-i-VI-VII-i-VI-VII-i, D Dorian). Layer: adds full tutti war drums + cymbal crashes + croak percussion. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bonus_l0
- Seed: `1507881710`
- Recipe: 120 BPM 4/4, 32 bars (64.0s), adaptive bonus stem l0 (progression i-VII-VI-VII, 8 bars/chord, D Dorian). Layer: hurdy-gurdy drone + Karplus-Strong lute 8th notes + string pad (higher energy than base). Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bonus_l1
- Seed: `1507881710`
- Recipe: 120 BPM 4/4, 32 bars (64.0s), adaptive bonus stem l1 (progression i-VII-VI-VII, 8 bars/chord, D Dorian). Layer: war-drum/percussion hits on all 4 beats, strong accents on 1 & 3. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bonus_l2
- Seed: `1507881710`
- Recipe: 120 BPM 4/4, 32 bars (64.0s), adaptive bonus stem l2 (progression i-VII-VI-VII, 8 bars/chord, D Dorian). Layer: sustained choir 'aah' chords, 2 bars per hit. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### mus_bonus_l3
- Seed: `1507881710`
- Recipe: 120 BPM 4/4, 32 bars (64.0s), adaptive bonus stem l3 (progression i-VII-VI-VII, 8 bars/chord, D Dorian). Layer: full brass chord stabs, 4 bars per hit. Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.

### sfx_banner_rattle_v1
- Seed: `610533496`
- Recipe: fabric/metal rattle: bandpassed noise gated at ~10Hz flap rate, ~350ms

### sfx_banner_rattle_v2
- Seed: `631663183`
- Recipe: fabric/metal rattle: bandpassed noise gated at ~12Hz flap rate, ~380ms

### sfx_banner_rattle_v3
- Seed: `669045782`
- Recipe: fabric/metal rattle: bandpassed noise gated at ~14Hz flap rate, ~410ms

### sfx_books_collide_impact
- Seed: `660198385`
- Recipe: biggest impact: crack + deep sub boom (D1) + big choir hit + glass-shimmer noise + 10 scattered bell hits across a long reverb tail, ~3s

### sfx_books_fly_whoosh
- Seed: `2016652756`
- Recipe: four whooshes staggered 60ms apart, panned L->R, each accelerating and converging toward the impact, ~0.7s

### sfx_books_windup
- Seed: `1227732982`
- Recipe: page-rattle noise gated at 24Hz flutter + rising filtered inhale noise, ~0.4s

### sfx_coin_shower_v1
- Seed: `1484462383`
- Recipe: 22 coin-tick hits scattered across ~0.9s with randomized D-major-scale pitches

### sfx_coin_shower_v2
- Seed: `1505325848`
- Recipe: 26 coin-tick hits scattered across ~0.9s with randomized D-major-scale pitches

### sfx_coin_shower_v3
- Seed: `1543490881`
- Recipe: 30 coin-tick hits scattered across ~0.9s with randomized D-major-scale pitches

### sfx_confetti_pop_v1
- Seed: `1752340000`
- Recipe: crack transient + brief paper-noise burst + tiny high bell sparkle, ~250ms

### sfx_confetti_pop_v2
- Seed: `1773206551`
- Recipe: crack transient + brief paper-noise burst + tiny high bell sparkle, ~250ms

### sfx_confetti_pop_v3
- Seed: `1811300942`
- Recipe: crack transient + brief paper-noise burst + tiny high bell sparkle, ~250ms

### sfx_count_tick_v1
- Seed: `320833105`
- Recipe: two-partial metallic coin tick, pitched D-major-scale step 0, ~80ms

### sfx_count_tick_v2
- Seed: `316533862`
- Recipe: two-partial metallic coin tick, pitched D-major-scale step 1, ~80ms

### sfx_count_tick_v3
- Seed: `278614591`
- Recipe: two-partial metallic coin tick, pitched D-major-scale step 2, ~80ms

### sfx_count_tick_v4
- Seed: `291059720`
- Recipe: two-partial metallic coin tick, pitched D-major-scale step 3, ~80ms

### sfx_count_tick_v5
- Seed: `336998029`
- Recipe: two-partial metallic coin tick, pitched D-major-scale step 4, ~80ms

### sfx_flash_shimmer
- Seed: `2046498626`
- Recipe: bell-partial arpeggio (D-F-A-D) + high-passed sparkle noise swell with decaying cutoff, ~1.5s

### sfx_heartbeat_v1
- Seed: `606992634`
- Recipe: lub-dub: two low sub-boom thumps (D1-ish) ~190ms apart, ~450ms total

### sfx_heartbeat_v2
- Seed: `636457677`
- Recipe: lub-dub: two low sub-boom thumps (D1-ish) ~190ms apart, ~450ms total

### sfx_heartbeat_v3
- Seed: `665398420`
- Recipe: lub-dub: two low sub-boom thumps (D1-ish) ~190ms apart, ~450ms total

### sfx_hexbook_land_1
- Seed: `1913937440`
- Recipe: escalating stinger level 1: pizzicato pluck (D4, Karplus-Strong) + bell partial hit (D5) on D

### sfx_hexbook_land_2
- Seed: `1884479609`
- Recipe: escalating stinger level 2: pizzicato pluck (D4, Karplus-Strong) + bell partial hit (D5) on D; + choir chord on F

### sfx_hexbook_land_3
- Seed: `1905297998`
- Recipe: escalating stinger level 3: pizzicato pluck (D4, Karplus-Strong) + bell partial hit (D5) on D; + choir chord on F; + brass chord on A

### sfx_hexbook_teeth_snap_v1
- Seed: `2045819632`
- Recipe: two quick bony-crack transients (upper/lower jaw) + short wet-noise burst, ~180ms

### sfx_hexbook_teeth_snap_v2
- Seed: `2016596167`
- Recipe: two quick bony-crack transients (upper/lower jaw) + short wet-noise burst, ~180ms

### sfx_hexbook_teeth_snap_v3
- Seed: `2054450846`
- Recipe: two quick bony-crack transients (upper/lower jaw) + short wet-noise burst, ~180ms

### sfx_hexbook_trigger_impact
- Seed: `1844715111`
- Recipe: crack transient + sub boom (D1) + choir hit chord (Dm) + noise debris + 6 randomized bell shimmer hits scattered across a 1.8s tail, ~2.5s total

### sfx_magic_shockwave
- Seed: `733500467`
- Recipe: rippling band-swept noise (sine-modulated lowpass cutoff) + 4 scattered bell shimmer accents, ~1s

### sfx_reel_stop_v1
- Seed: `492668894`
- Recipe: stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)

### sfx_reel_stop_v2
- Seed: `480243177`
- Recipe: stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)

### sfx_reel_stop_v3
- Seed: `517559216`
- Recipe: stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)

### sfx_reel_stop_v4
- Seed: `521877895`
- Recipe: stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)

### sfx_reel_stop_v5
- Seed: `441724674`
- Recipe: stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)

### sfx_sparkle_burst_v1
- Seed: `843922722`
- Recipe: six randomized bell-partial hits (D minor scale tones) scattered over ~1s

### sfx_sparkle_burst_v2
- Seed: `865031957`
- Recipe: six randomized bell-partial hits (D minor scale tones) scattered over ~1s

### sfx_sparkle_burst_v3
- Seed: `835316044`
- Recipe: six randomized bell-partial hits (D minor scale tones) scattered over ~1s

### sfx_spin_loop
- Seed: `450719230`
- Recipe: seamless 1.25s (2 beats @96 BPM) loop built entirely with circular FFT filtering so every layer tiles exactly: periodic 10-tick rattle (lowpass 2.6kHz), bandpass magical-whoosh noise bed with a 1-cycle amplitude swell, sub rumble, circular reverb

### sfx_spin_windup_v1
- Seed: `1361407477`
- Recipe: rising filtered-noise whoosh (sweep 350->2400Hz) + quiet D3 pitch glide for magical colour

### sfx_spin_windup_v2
- Seed: `1357318082`
- Recipe: rising filtered-noise whoosh (sweep 350->2400Hz) + quiet D3 pitch glide for magical colour

### sfx_spin_windup_v3
- Seed: `1386330523`
- Recipe: rising filtered-noise whoosh (sweep 350->2400Hz) + quiet D3 pitch glide for magical colour

### sfx_swoop_whoosh
- Seed: `1655802926`
- Recipe: long camera-swoop whoosh: gaussian bandpass-sweep noise panned L->R over 1.1s

### sfx_symbol_land_v1
- Seed: `2091111993`
- Recipe: soft low-passed dust puff, ADSR shaped (~200ms)

### sfx_symbol_land_v2
- Seed: `2103557134`
- Recipe: soft low-passed dust puff, ADSR shaped (~200ms)

### sfx_symbol_land_v3
- Seed: `2133262935`
- Recipe: soft low-passed dust puff, ADSR shaped (~200ms)

### sfx_symbol_land_v4
- Seed: `2128963680`
- Recipe: soft low-passed dust puff, ADSR shaped (~200ms)

### sfx_symbol_pop_v1
- Seed: `521899266`
- Recipe: bright Karplus-Strong pluck pop + short brass blip, pitch escalates per symbol (variant 0), ~250ms

### sfx_symbol_pop_v2
- Seed: `517596981`
- Recipe: bright Karplus-Strong pluck pop + short brass blip, pitch escalates per symbol (variant 1), ~250ms

### sfx_symbol_pop_v3
- Seed: `480205164`
- Recipe: bright Karplus-Strong pluck pop + short brass blip, pitch escalates per symbol (variant 2), ~250ms

### sfx_symbol_pop_v4
- Seed: `492647259`
- Recipe: bright Karplus-Strong pluck pop + short brass blip, pitch escalates per symbol (variant 3), ~250ms

### sfx_tease_miss_deflate
- Seed: `31925785`
- Recipe: descending brass glissando (D3 sliding down a 4th) with breath noise, soft deflating release, ~1s

### sfx_tease_riser
- Seed: `166820131`
- Recipe: string tremolo crescendo + choir swell + rising low-pass-swept noise, exact 1.75s rise (peak) + 0.4s release tail = 2.15s total, chord D minor i

### sfx_win_impact
- Seed: `1594397975`
- Recipe: crack transient + timpani (D2) + brass stab chord (D minor) + 4 scattered bell sparkle accents, ~1.8s

### sfx_win_neutral_soft
- Seed: `2023159179`
- Recipe: plain two-note soft tone (A4+D4, no chord/fanfare), short and understated so it never reads as a celebration, ~0.5s

### sting_bigwin_resolve
- Seed: `1036541924`
- Recipe: full-orchestra D MAJOR resolve: brass + choir + strings + timpani + war drum + cymbal, big reverb tail, ~3s; doubles as the skippable big-win end sting

### sting_hexhour_arrival
- Seed: `927233985`
- Recipe: brass fanfare (two hits, D minor i, on the beat) + sustained choir + timpani downbeat, ~3s

### sting_tier_bighex
- Seed: `1152172654`
- Recipe: tier 1/4 escalating stinger @ 124.138 BPM: brass hit + string pad (D minor i)

### sting_tier_croakmancer
- Seed: `1326193786`
- Recipe: tier 4/4 escalating stinger @ 124.138 BPM: brass hit + string pad (D minor i); + choir; + war drums; + full orchestra tutti + cymbal crash + 3-voice croak chorus

### sting_tier_epichex
- Seed: `1714160308`
- Recipe: tier 3/4 escalating stinger @ 124.138 BPM: brass hit + string pad (D minor i); + choir; + war drums

### sting_tier_megahex
- Seed: `395277746`
- Recipe: tier 2/4 escalating stinger @ 124.138 BPM: brass hit + string pad (D minor i); + choir

### sting_win_resolve
- Seed: `405061700`
- Recipe: D MAJOR resolving chord: brass + choir + strings + timpani hit together, long reverb tail, ~2.5s

### ui_cast_press_v1
- Seed: `1137668463`
- Recipe: click transient (0-12ms highpassed crack) + felt thunk body (sub-boom low-passed ~900Hz, D3)

### ui_cast_press_v2
- Seed: `1108155224`
- Recipe: click transient (0-12ms highpassed crack) + felt thunk body (sub-boom low-passed ~900Hz, D3)

### ui_cast_press_v3
- Seed: `1078699265`
- Recipe: click transient (0-12ms highpassed crack) + felt thunk body (sub-boom low-passed ~900Hz, D3)
