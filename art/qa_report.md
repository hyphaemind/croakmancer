# QA report (brief v3)

## Checkpoint 1: style frames (reference only, not shipped)

| Item | SF-A | SF-B | SF-C |
| --- | --- | --- | --- |
| Frame size 1920x1080, phone preview 640x360 | pass | pass | pass |
| Thumbnail test at phone size | strongest | pass | pass |
| One light direction, rim light | pass | pass | pass |
| No AI artifacts on H1 | pass | eyes read closed | pass |
| No text or letter-like glyphs | banner marks in BG | pass | rune is a letter R; banner runes |
| Symbol colors distinct | pass | pass | pass |
| Brief details on H1 (crown over one eye, blank stare) | pass | partial | pass |

Background removal: navy halos removed by the border flood fill; the blue rim glow painted into the
raw images still reads slightly translucent at the toad's lower sides. Proper cutouts with clean
alpha are part of the phase 2 pipeline (brief section 7, steps 3 and 4).
