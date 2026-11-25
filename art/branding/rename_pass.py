"""CROAKMANCER rename pass (names only; asset IDs unchanged).

Applies the user's name map to the active art set. Skipped on purpose:
- art/_archive, art/_v1_archive, art/_v2_rejected: dated history of rejected looks.
- Verbatim generator prompts (fenced blocks in art/prompts.md, art/_raw/**/*.json): records of
  what was actually submitted.
- The GitHub repo slug `toadally-miscast` (renaming the repo is a separate decision).
Run from the repo root: python art/branding/rename_pass.py [--check]
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLUG = 'toadally-miscast'

# Code identifiers and mockup copy that need a specific replacement, applied first.
CODE = [
    ('<h1>Toadally<br><em>Miscast</em></h1>', '<h1 class="title-one-line">Croakmancer</h1>'),
    ('aria-label="Spell wheel"', 'aria-label="Hex Wheel"'),
    ('<span class="overline">THE SPELL WHEEL</span><strong>Royal Astrolabe</strong>', '<span class="overline">THE ROYAL</span><strong>Hex Wheel</strong>'),
    ('id="astrolabe"', 'id="hex-wheel"'), ("'#astrolabe'", "'#hex-wheel'"),
    ('<div class="pond-title">Lily Font</div>', '<div class="pond-title">Royal Hoard</div>'),
    ('POND · BANKED TOADS', 'BANKED HEX TOADS'),
    ('MISCAST METER', 'BACKFIRE CANDLES'), ('miscast charges', 'Backfire charges'),
    ('to the ancient art of miscasting', 'to the ancient art of hexing'),
    ('King Croaksworth seated on his throne', 'King Croakus the Unblinking seated on his throne'),
    ('By order of King Croaksworth', 'By order of King Croakus'),
    ('Croaksworth presiding', 'King Croakus presiding'),
    ("'CROAKSWORTH   /   CASTING FOLIO  I'", "'KING CROAKUS THE UNBLINKING   /   CASTING FOLIO  I'"),
    ('pond-title', 'hoard-title'), ('pond-line', 'hoard-line'), ('class="pond"', 'class="hoard"'),
    ('.pond,', '.hoard,'), ('url(#pond)', 'url(#hoard)'), ('id="pond"', 'id="hoard"'),
    ('toadally-citadel-preferences-v1', 'croakmancer-citadel-preferences-v1'),
    ("'FREE SPINS 10 START STAGE 1 POND 5x'", "'HEX HOUR SPINS 10 START STAGE 1 ROYAL HOARD 5x'"),
    ("'FREE SPINS 10 START STAGE 0'", "'HEX HOUR SPINS 10 START STAGE 0'"),
    ('<dt>Free spins</dt>', '<dt>Hex Hour spins</dt>'),
    ('Royal spellbook', 'Royal Hexbook'),
    ('B1_bribe_the_toad_2x.png', 'B1_bribe_the_king_2x.png'), ('B2_super_miscast_2x.png', 'B2_royal_backfire_2x.png'),
    ('polymorph wave', 'transmute wave'), ('# pond, Backfire Candles', '# Royal Hoard, Backfire Candles'),
    ('[ MISCAST ]', '[ BACKFIRE]'), ('[ METER   ]', '[ CANDLES ]'),
]

# Names (order matters: longest phrases first).
NAMES = [
    ('Toadally Miscast', 'Croakmancer'), ('TOADALLY MISCAST', 'CROAKMANCER'),
    ('Mildly Magical, Concerning, Alert the Council, TOADALLY', 'Big Hex, Mega Hex, Epic Hex, CROAKMANCER'),
    ('You Are Now Legally a Toad', 'All Hail the Croakmancer'), ('You are now legally a toad', 'All Hail the Croakmancer'),
    ('Archmage Croaksworth', 'King Croakus the Unblinking'), ('Archmage Sneeze', 'Royal Sneeze'),
    ('King Croaksworth', 'King Croakus'), ('Croaksworth', 'Croakus'), ('croaksworth', 'croakus'),
    ('Bribe the Toad', 'Bribe the King'), ('Super Miscast', 'Royal Backfire'),
    ('Catastrophic Miscast', 'Backfire'), ('Miscast Meter', 'Backfire Candles'), ('Miscast meter', 'Backfire Candles'),
    ('miscast meter', 'Backfire Candles'), ('MISCAST METER', 'BACKFIRE CANDLES'),
    ('Spellbook scatter', 'Hexbook scatter'), ('Spellbook', 'Hexbook'), ('spellbook', 'hexbook'),
    ('SPELL WHEEL', 'HEX WHEEL'), ('Spell Wheel', 'Hex Wheel'), ('Spell wheel', 'Hex Wheel'), ('spell wheel', 'Hex Wheel'),
    ('Royal Astrolabe', 'Hex Wheel'), ('astrolabe', 'Hex Wheel'), ('Astrolabe', 'Hex Wheel'),
    ('Polymorph', 'Transmute'), ('Toad Rain', 'Toad Storm'), ('Fizzle', 'Dud'),
    ('Spell-Off', 'Hex Hour'),
    (re.compile(r'(\d+(?:, \d+)*(?: or \d+)?) free spins'), r'\1 Hex Hour spins'),
    (re.compile(r'\b([Ff])ree spin\b(?!s)'), 'Hex Hour spin'), ('CROAKSWORTH', 'CROAKUS'),
    ('Free spins', 'Hex Hour'), ('free spins', 'Hex Hour'), ('Free Spins', 'Hex Hour'), ('FREE SPINS', 'HEX HOUR'),
    ('the Pond', 'the Royal Hoard'), ('The Pond', 'The Royal Hoard'), (re.compile(r'\bPond\b'), 'Royal Hoard'), ('POND', 'ROYAL HOARD'),
    # The multiplier symbol: capitalized Toad(s) on its own, not Toad Storm / Toadquake / Hex Toad.
    (re.compile(r'(?<![A-Za-z-])(?<!Hex )Toad(s?)(?![A-Za-z])(?! Storm)'), r'Hex Toad\1'),
    # Remaining standalone Miscast refers to the candle meter stages.
    (re.compile(r'\bMiscast\b'), 'Backfire'), (re.compile(r'\bmiscasting\b'), 'hexing'),
]

FILES = ['README.md', 'docs/ART_BRIEF_croakmancer.md', 'art/prompts.md', 'art/qa_report.md',
         'art/_anchor/approved_direction.md', 'art/_src/h1_pipeline.py', 'art/spine/H1_croakus/RIG_PLAN.md',
         'art/spine/citadel-motion/motion-host.js']
FILES += [str(p.relative_to(ROOT)).replace('\\', '/') for p in (ROOT / 'art/citadel').rglob('*')
          if p.suffix in {'.md', '.js', '.css', '.html', '.py', '.svg', '.mjs'}]

def apply(text, rules):
    for old, new in rules:
        text = old.sub(new, text) if hasattr(old, 'sub') else text.replace(old, new)
    return text

def rename_text(text, keep_fences):
    text = text.replace(SLUG, '\0SLUG\0').replace('ART_BRIEF_toadally_miscast', 'ART_BRIEF_croakmancer')
    if keep_fences:  # leave verbatim submitted prompts untouched
        parts = re.split(r'(```.*?```)', text, flags=re.S)
        text = ''.join(p if p.startswith('```') else apply(apply(p, CODE), NAMES) for p in parts)
    else:
        text = apply(apply(text, CODE), NAMES)
    return text.replace('\0SLUG\0', SLUG)

def main(check=False):
    changed = []
    for rel in sorted(set(FILES)):
        p = ROOT / rel
        if not p.exists():
            continue
        raw = p.read_bytes()
        crlf = b'\r\n' in raw
        old = raw.decode('utf-8').replace('\r\n', '\n')
        new = rename_text(old, keep_fences=rel == 'art/prompts.md')
        if new != old:
            changed.append(rel)
            if not check:
                p.write_bytes((new.replace('\n', '\r\n') if crlf else new).encode('utf-8'))
    print('\n'.join(changed))

if __name__ == '__main__':
    main('--check' in sys.argv)
