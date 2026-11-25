"""Croakmancer AI foley specs: one entry per shipped sound that uses an ElevenLabs take.

Each prompt describes what the player sees at the cue's frame (timeline.js) in concrete
materials: gold-trimmed dark stone reel cells, glass potion and gem symbols, a purple
leather Hexbook with teeth, gold coins, a green proclamation plaque flanked by gold trumpets.
No artist, franchise or third-party work is named.

fit modes (applied by build_ai.py):
  onset    cut 4 ms before the first strong onset, keep up to `maxS`, fade the tail
  peak_at  place the loudest 10 ms window at `atS` (whoosh into an impact), cut at `cutS`
  loop     whole take is a seamless loop (generated with loop=True)
  split    the take holds several separate hits; cut out `count` of them as variants
`code` mixes the procedural layer from build_library.py under the AI take (tonal parts stay in
the game key, D minor); `codeDb` is its gain relative to the AI layer.
"""

NO = ', no music, no voice, no speech'

SPECS = [
    # Beat 1: launch
    dict(name='ui_cast_press', anchorDb=-6, variants=3, dur=0.5, infl=0.7, fit='onset', maxS=0.16,
         prompt='single press of a heavy gold-plated button set in carved stone, crisp metallic click with a short dull thunk underneath, close, dry, tiny brass ring' + NO),
    dict(name='sfx_spin_windup', variants=3, dur=0.6, infl=0.6, fit='onset', maxS=0.42,
         prompt='a heavy stone slot reel lifts slightly and starts to spin: short stone scrape then a fast rising airy whoosh that accelerates and cuts off at full speed, fantasy game' + NO),
    dict(name='sfx_spin_loop', variants=1, dur=4.0, infl=0.5, fit='loop', loop=True,
         prompt='continuous fast spinning of stone slot reels full of glass potion bottles and gems: steady low clattering rattle, smooth airy magical whoosh, constant level, seamless loop' + NO),
    dict(name='sfx_reel_stop', anchorDb=-6, variants=5, dur=0.5, infl=0.7, fit='onset', maxS=0.36,
         prompt='a heavy carved stone slot reel slams to a sudden stop: sharp wooden clack, deep stone thunk, brief rattle of glass bottles settling, close, dry' + NO),
    dict(name='sfx_symbol_land', anchorDb=-6, variants=4, dur=0.5, infl=0.7, fit='onset', maxS=0.24,
         prompt='a small glass potion bottle drops onto a stone slab: soft bright glass clink, light thud, tiny puff of dust, quiet and short' + NO),
    # Beat 2: Hexbook tease
    dict(name='sfx_hexbook_land', levels=3, dur=1.2, infl=0.65, fit='onset', maxS=1.3, code=True, codeDb=-4,
         prompts=['a purple leather spellbook slams down onto stone: thick leather thump, small magical sparkle' + NO,
                  'a heavy purple leather spellbook slams down onto stone: deep leather thump, page flutter, bright magical sparkle burst' + NO,
                  'a huge heavy purple leather spellbook slams down onto stone with force: deep booming leather thump, stone crack, big magical sparkle burst and glowing hum' + NO]),
    dict(name='sfx_heartbeat', anchorDb=-6, variants=3, dur=0.6, infl=0.75, fit='onset', maxS=0.34,
         prompt='one single fast deep heartbeat, quick lub-dub, heavy sub thump, tense cinematic, dry' + NO),
    dict(name='sfx_hexbook_trigger_impact', anchorDb=-6, variants=1, dur=2.5, infl=0.6, fit='onset', maxS=2.5, code=True, codeDb=-6,
         prompt='a huge heavy spellbook slams down onto a stone game board: massive deep boom, sharp stone crack, magical energy blast, glittering debris falling, epic fantasy impact' + NO),
    dict(name='sfx_magic_shockwave', variants=1, dur=1.2, infl=0.6, fit='onset', maxS=1.1,
         prompt='violet magical shockwave ripples outward across a stone board: deep soft whoomp, rippling airy energy wave, faint sparkle tail' + NO),
    dict(name='sfx_hexbook_teeth_snap', anchorDb=-6, variants=3, dur=0.5, infl=0.75, fit='onset', maxS=0.22,
         prompt='a leather book with sharp teeth snaps its jaws shut: hard bony chomp of teeth clacking together, leather slap, very short' + NO),
    dict(name='croak_comic', anchorDb=-12, variants=5, dur=0.8, infl=0.7, fit='onset', maxS=0.7,
         prompts=['one single funny deep bullfrog croak, throaty, comedic, close, dry' + NO,
                  'one short surprised frog ribbit, two quick pulses, comedic, close, dry' + NO,
                  'one low lazy bullfrog croak, slow and wobbly, comedic, close, dry' + NO,
                  'one squeaky high little frog croak, comedic, close, dry' + NO,
                  'one smug bullfrog croak with a rising end, comedic, close, dry' + NO]),
    dict(name='sfx_tease_miss_deflate', variants=1, dur=1.2, infl=0.6, fit='onset', maxS=1.1, code=True, codeDb=-3,
         prompt='magic fizzles out in disappointment: soft sad deflating whoosh, sputtering sparkle that dies out, comedic letdown' + NO),
    # Hex Hour cinematic
    dict(name='sfx_books_windup', variants=1, dur=0.5, infl=0.6, fit='onset', maxS=0.2,
         prompt='heavy books pull back quickly: fast flutter of pages and a short leather creak with a sharp inhale whoosh' + NO),
    # take 1 peaked at 0.34 s and left a silent gap on the fly frames; takes 2-3 asked for a steady build.
    # Take 3 rises for 0.6 s and stops at its loudest point: exactly the fly (frame 30) to collide (66) span.
    dict(name='sfx_books_fly_whoosh', variants=1, dur=1.5, infl=0.65, take='raw/sfx_books_fly_whoosh_take3.mp3', fit='onset', maxS=0.62,
         prompt='four heavy leather books fly fast through the air toward each other: one continuous whoosh that starts immediately and builds steadily louder and faster for one second, fluttering pages, ending at its loudest point, no impact, no music, no voice'),
    dict(name='sfx_books_collide_impact', variants=1, take='raw/sfx_books_collide_impact_take2.mp3', fit='onset', onsetAfterS=0.3, maxS=2.4,
         prompt='(approved A/B take 2, see PROMPTS.md)'),
    dict(name='sfx_flash_shimmer', variants=1, dur=1.6, infl=0.55, fit='onset', maxS=1.5,
         prompt='bright magical white flash: crystalline shimmer burst that decays smoothly, airy glittering' + NO),
    dict(name='sfx_swoop_whoosh', variants=1, dur=1.3, infl=0.55, fit='onset', maxS=1.2,
         prompt='deep cinematic camera swoop whoosh diving down into a misty night swamp, airy wind, smooth' + NO),
    dict(name='amb_swamp_frogs', variants=1, dur=16, infl=0.45, fit='loop', loop=True,
         prompt='calm night swamp ambience: many distant frogs croaking, crickets, gentle water lapping, soft wind in reeds, seamless loop' + NO),
    # Beat 3: King Croakus win
    dict(name='sfx_symbol_pop', anchorDb=-6, variants=4, dur=0.5, infl=0.7, fit='onset', maxS=0.26,
         prompt='a gold-framed game tile pops forward: bright short magical pop with a tiny gold chime, cheerful' + NO),
    dict(name='sfx_win_impact', variants=1, dur=2.0, infl=0.6, fit='onset', maxS=1.8, code=True, codeDb=-3,
         prompt='a big golden win impact: heavy gold coins burst out with a deep thump, bright shimmering cymbal swell, glittering tail' + NO),
    dict(name='sfx_sparkle_burst', variants=3, dur=1.0, infl=0.6, fit='onset', maxS=1.0,
         prompt='burst of magical golden sparkles: glittering chimes scattering outward, bright, short tail' + NO),
    dict(name='sfx_count_tick', variants=5, dur=2.5, infl=0.7, fit='split', count=5, maxS=0.06,
         prompt='a series of single small gold coin ticks, each separate with short silence between, light metallic click' + NO),
    dict(name='croak_royal', anchorDb=-12, variants=1, dur=1.0, infl=0.7, fit='onset', maxS=0.9,
         prompt='one slow dignified very deep bullfrog croak, low and resonant, regal, in a stone hall with slight reverb' + NO),
    # Big win proclamation
    dict(name='sfx_banner_rattle', anchorDb=-6, variants=3, dur=1.0, infl=0.6, fit='onset', maxS=0.7,
         prompt='a heavy wooden proclamation plaque with gold trim slams into place and shakes: wooden knock, short rattle, small metal jingle' + NO),
    dict(name='sfx_coin_shower', anchorDb=-12, variants=3, dur=1.2, infl=0.6, fit='onset', maxS=0.95,
         prompt='shower of gold coins pouring and clinking onto stone, bright jingling cascade' + NO),
    dict(name='sfx_confetti_pop', anchorDb=-6, variants=3, dur=0.8, infl=0.65, fit='onset', maxS=0.6,
         prompt='a confetti cannon pops: short puff burst followed by fluttering paper confetti' + NO),
    dict(name='croak_chorus', variants=1, dur=1.6, infl=0.6, fit='onset', maxS=1.5,
         prompt='a crowd of many frogs croaking together in an excited burst, comical, swamp' + NO),
]


def jobs():
    """(sound file name, prompt, spec) for every generation; one take per shipped variant."""
    out = []
    for s in SPECS:
        if 'levels' in s:
            for i in range(s['levels']):
                out.append((f"{s['name']}_{i + 1}", s['prompts'][i], s))
        elif s['fit'] == 'split':
            out.append((s['name'], s['prompt'], s))
        elif s['variants'] > 1:
            for v in range(1, s['variants'] + 1):
                p = s['prompts'][v - 1] if 'prompts' in s else s['prompt']
                out.append((f"{s['name']}_v{v}", p, s))
        elif 'take' not in s:
            out.append((s['name'], s['prompt'], s))
    return out
