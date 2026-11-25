"""Format the saved audit results and manual visual decisions as one report section.
Prints to stdout; does not overwrite the historical QA report.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render():
    audit = json.loads((HERE/'audit.json').read_text(encoding='utf-8'))
    manual = {}
    for item in (HERE/'visual_checks.tsv').read_text(encoding='utf-8').splitlines()[1:]:
        key, flags, weakness = item.split('\t')
        assert key not in manual and len(flags) == 8 and set(flags) <= set('PNF'), key
        manual[key] = (flags, weakness)
    assert list(manual) == list(audit['assets'])
    statuses = {'P':'Pass', 'N':'Pass with note', 'F':'Fail'}
    cols = ['ID','Sizes and source','128 px / quick read','Lighting and rim','AI artifacts','Alpha','Symbol color','Adult character','Rig or parallax','Glow','No text / brand','Approved style','Paint-over log','Weakest visible detail']
    rows = []
    for key, entry in audit['assets'].items():
        t, light, art, hue, adult, rig, text, style = map(statuses.__getitem__, manual[key][0])
        s = entry['status']
        rows.append('| '+' | '.join((key,s['size_source'],t,light,art,s['rgba_alpha'],hue,adult,rig,s['glow'],text,style,s['provenance'],manual[key][1]))+' |')
    assert len(rows) == audit['total'] == 47
    sources = {s['path']: s for r in audit['assets'].values() for s in r['sources'] if s['kind']=='regenerable PSD'}
    assert len(sources)==8 and all(s['present'] and s['ignored'] and not s['tracked'] and not s['issues'] for s in sources.values())
    assert len(audit['failures']) == 20
    edge_ids = [key for key,r in audit['assets'].items() if any(f.get('edge_probe',{}).get('review') for f in r['images'])]
    frame_counts = '/'.join(r['metadata']['detail']['video']['nb_read_frames'] for key,r in audit['assets'].items() if key.startswith('X'))
    lines = [
        '## Phase 8 final QA', '',
        f"**Disposition: not fully brief-compliant.** Audited all {audit['total']} requested production IDs/groups. {len(audit['failures'])} have strict delivery failures. `qa/audit.py` writes `qa/audit.json` and `qa/audit_table.md`; `--strict` exits 1 on those failures. The legacy SF-A/SF-B/SF-C checkpoint proofs are indexed separately and are not shipping assets. The current style reference is `citadel/H1_wise.png`.", '',
        'The four contact sheets in `qa/` cover native 128 px symbols, UI, backgrounds with ambient samples, and VFX with particle samples. The visual pass is a static thumbnail proxy, not a timed half-second phone/player test or a frame-by-frame motion review. Rig notes use the source inspection and existing per-area QA, not a new playtest. No unintended lettering, third-party marks or watermarks were visible in the sampled assets. Review-sheet labels, engine overlay text and the separate approved wordmark are not baked into the production plates.', '',
        'Pass with note can mean criteria not applicable (for example adult character on a flask), a documented production convention, or a specific limitation. Alpha verdicts cover present exports only. The two-matte probe compares semitransparent pixels to nearby high-alpha color; a suspect score can also come from highlights, textures, fades or a deliberately soft edge. It is not proof of a halo or of fringe-free art.', '',
        f'All eight local background/loading PSDs opened with the expected 2x canvas and named normal/emission layers. They are regenerable source, not versioned. All five DragonBones skeleton/atlas triplets passed structural checks; the area README records the earlier Edge runtime test, which was not rerun here. The six VFX previews decoded with ffprobe at 30 fps and {frame_counts} frames respectively. The ambient metadata describes 24-frame loops at 12 fps; only representative static poses were visually sampled here.', '',
        '| '+' | '.join(cols)+' |', '| '+' | '.join(['---']*len(cols))+' |', *rows, '',
        '### Missing or flagged', '',
        '- **Seven missing layered symbol PSDs:** L1, L2, L3, L4, L5, S and T. All have a flattened 1024 px RGBA master, both required PNG sizes and 2x additive emission. Flattened PNG plus processing code does not satisfy the layered PSD request. Premiums have both layered PSDs and DragonBones packages.',
        '- **Thirteen native-density-only groups:** AMB1-AMB6, X1-X6 and the VFX particle group (four textures). The brief gives no pixel dimensions for these groups, so the audit uses the documented native grid as 1x and flags the missing independent 2x masters. An interpolated atlas would not be a master. Existing native glow plates are present where needed; AMB4 is itself the additive shafts layer. Symbol emission ships at 2x only.',
        '- **UI source conventions:** F1, P1, M1, U1, U2 and the main W1 wheel have procedural or component sources, not single hand-authored layered PSDs. W1 does ship three painted icon PSDs, separate moving plates and spin data. B1, B2, G1 and all four G2 tiers ship PSDs. G1 is the text-free emblem, not the approved stacked wordmark.',
        '- **Paint-over:** the delivery documents code masks, keying, blend, color, light and edge work rather than human paint-over. Premium hidden material combines v8 Meshy plates with registered code compositing. Artist cleanup remains optional for the weakest details in the table; nothing artistic was changed in this audit.',
        '- **Background reveals:** hidden areas are code fills, safe only for the documented preview amplitude: BG1 up to ±5 px horizontal / ±3 px vertical; BG2 up to ±11 px horizontal / ±6 px vertical at 1280x720. The regenerable PSDs are gitignored by design and depend on the local Real-ESRGAN build/cache; clean-checkout regeneration was not rerun.',
        '- **DragonBones approximations:** H1 replaces the true gold burst with one fading glow; H3 uses a fixed chair pivot; H4 scales the beard rather than performing the radial deformation. H2 steam/flames and H5 rain/lightning, some other particles, and pixel-warp breathing do not carry over. Glow slots use normal blending until the engine applies runtime-compatible additive blending. Do not treat preview parity as proof of full VFX parity.',
        '- **Matte and readability follow-ups:** heuristic review on '+', '.join(edge_ids)+'. No clear background-colored halo was visible on the dark contact sheets, but small bright-matte edge artifacts are not ruled out. L2/L5 and H1/L3/T share hue families; shape and framing carry the distinction. X3 is a continuous ring now, but recurring tufts still look bead-like at reel scale. Recheck these on a real phone with live motion before declaring all section 9 visual items closed.',
        '- **Rights and distribution:** the project decision excludes real-money use. `docs/LEGAL_REVIEW.md` records that ElevenLabs paid non-beta generation is the commercial-license path, and flags browser delivery of isolated SFX or sound sprites as a separate redistribution issue even with a paid plan. Meshy outputs are not guaranteed unique or exclusive. This audit does not clear commercial audio distribution or grant exclusivity; keep the job/plan records and revisit rights if scope changes.',
        '- **Mechanical fixes:** none. There was no isolated corrupt or mis-sized export or missing required native glow that an existing targeted build flag could restore. The outstanding PSD and density deliverables require new source/exports or a documented scope decision, not an audit-time rebuild. No assets were moved.'
    ]
    text = '\n'.join(lines)
    assert '\u2014' not in text
    return text


if __name__=='__main__':
    print(render())
